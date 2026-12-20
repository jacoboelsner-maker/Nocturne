"""Tests for the player's-own-key route: the Claude, OpenAI, Grok and Gemini
providers against stand-in services on this PC, the error messages, key storage, the
Settings endpoints and the cost estimate. No real service is called and no
real key is needed.

    python -m unittest tests.test_providers -v

The Claude tests need the official SDK (pip install anthropic) and are skipped
without it.
"""
import ctypes
import json
import os
import stat
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from tools.suspect_brain import Engine, GameState, cost, keystore, server
from tools.suspect_brain.player_ai import PlayerAI, check
from tools.suspect_brain.prompt import build_request
from tools.suspect_brain.providers import catalog, make
from tools.suspect_brain.providers._chat_http import stream_chat
from tools.suspect_brain.providers.errors import SETUP, TEXT, ProviderError
from tools.suspect_brain.providers.hosted import HostedChatProvider

try:
    import anthropic  # noqa: F401
    HAVE_SDK = True
except ImportError:
    HAVE_SDK = False

KEY = "sk-test-SECRET-0123456789abcdef"
# Seconds allowed when calling a port nothing listens on. Linux refuses at once; Windows takes
# about 2 s to give up, so a 2 s limit was reported as "timeout" instead of "offline" there.
REFUSED_TIMEOUT = 10
LINE = ["Campari soda ", "at dinner. ", "[emotion:calm]"]
ROOT = Path(__file__).parent.parent


def request_for(suspect="lucia", text="What did you drink tonight?"):
    e = Engine(None)
    return build_request(suspect, e.state, text, e.resolve(suspect, text))


# Windows takes about two seconds to refuse a closed local port; a shorter timeout would win the race
# and the brain would rightly report "timeout" instead of "offline".
REFUSED_TIMEOUT = 8 if os.name == "nt" else 2

class FakeService(BaseHTTPRequestHandler):
    """Plays a script: each request takes the next step (the last one repeats).
    A step is ("ok", [pieces]) or (status, body_dict, headers_dict)."""
    script, seen, gate = [("ok", LINE)], [], None
    protocol_version = "HTTP/1.0"
    # The same stand-in also answers as Ollama (the free AI on the player's PC): what it has
    # downloaded, what it has loaded (name -> memory size), and every question about either.
    pulled, loaded, asked = ["gemma4:12b"], {"gemma4:12b": 8192}, []
    pulls, unloads, pull_fails = [], [], False
    held_gb = 0.0               # graphics memory each loaded model reports holding

    def do_GET(self):
        cls = type(self)
        cls.asked.append(self.path)
        if self.path == "/api/ps":
            data = {"models": [{"name": n, "model": n, "context_length": c, "size_vram": int(cls.held_gb * 2 ** 30)}
                               for n, c in cls.loaded.items()]}
        elif self.path == "/api/tags":
            data = {"models": [{"name": n, "model": n} for n in cls.pulled]}
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def ollama(self, body, step):
        """Ollama's own chat format: one JSON object per line. A step may also be
        ("think", [pieces]): a model that only thinks, as gemma4 did on the PC."""
        cls = type(self)
        if step[0] not in ("ok", "think"):
            return self.answer(step)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        done = {"model": body["model"], "message": {"role": "assistant", "content": ""}, "done": True,
                "done_reason": "stop", "prompt_eval_count": 3100, "eval_count": 12, "load_duration": 5_000_000}
        cls.loaded[body["model"]] = body.get("options", {}).get("num_ctx", 4096)      # a call loads the model
        if body.get("stream") is False:
            return self.wfile.write(json.dumps({**done, "message": {"role": "assistant", "content": "ready"}}).encode())
        key = "thinking" if step[0] == "think" or body.get("think") is True else "content"
        for i, piece in enumerate(step[1]):
            self.wfile.write((json.dumps({"model": body["model"], "message": {"role": "assistant", key: piece}, "done": False}) + "\n").encode())
            self.wfile.flush()
            if i == 0 and cls.gate:
                cls.gate.wait(5)
        for extra in step[2:]:
            self.wfile.write((json.dumps(extra) + "\n").encode())
            if "error" in extra:
                return
        self.wfile.write((json.dumps(done) + "\n").encode())

    def do_POST(self):
        cls = type(self)
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/chat" and body.get("keep_alive") == 0 and not body.get("messages"):
            cls.unloads.append(body["model"])       # "let the model go": not a question, so not in `seen`
            cls.loaded.pop(body["model"], None)
            return self.answer((200, {"model": body["model"], "done": True, "done_reason": "unload"}))
        if self.path == "/api/pull":                # a download, in two halves, then the model is there
            cls.pulls.append(body["model"])
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            steps = [{"status": "pulling manifest"},
                     {"status": "pulling aaa", "digest": "aaa", "total": 1000, "completed": 500}]
            if cls.pull_fails:
                steps.append({"error": "pull model manifest: connection reset"})
            else:
                steps += [{"status": "pulling aaa", "digest": "aaa", "total": 1000, "completed": 1000},
                          {"status": "verifying sha256 digest"}, {"status": "success"}]
            for i, step in enumerate(steps):
                self.wfile.write((json.dumps(step) + "\n").encode())
                self.wfile.flush()
                if i == 1 and cls.gate:
                    cls.gate.wait(5)
            if not cls.pull_fails:
                cls.pulled.append(body["model"])
            return
        if self.path == "/api/chat":
            cls.seen.append({"path": self.path, "body": body, "headers": {k.lower(): v for k, v in self.headers.items()}})
            step = cls.script[min(len(cls.seen) - 1, len(cls.script) - 1)]
            try:
                return self.ollama(body, step)
            except (BrokenPipeError, ConnectionResetError):
                return
        cls.seen.append({"path": self.path, "body": body, "headers": {k.lower(): v for k, v in self.headers.items()}})
        step = cls.script[min(len(cls.seen) - 1, len(cls.script) - 1)]
        try:
            self.answer(step)
        except (BrokenPipeError, ConnectionResetError):     # the caller hung up early, as it should
            pass

    def answer(self, step):
        if step[0] == "ok":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.send_stream(step[1], *step[2:])
        else:
            data = json.dumps(step[1]).encode()
            self.send_response(step[0])
            for k, v in (step[2] if len(step) > 2 else {}).items():
                self.send_header(k, v)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

    def event(self, obj, name=None):
        if name:
            self.wfile.write(f"event: {name}\n".encode())
        self.wfile.write(f"data: {json.dumps(obj)}\n\n".encode())
        self.wfile.flush()

    def send_stream(self, pieces, tail=None):           # OpenAI chat-completions format
        for i, piece in enumerate(pieces):
            self.event({"choices": [{"delta": {"content": piece}}]})
            if i == 0 and type(self).gate:
                type(self).gate.wait(5)                 # hold the rest until the test has the first word
        if tail:
            self.event(tail)
        self.event({"choices": [], "usage": {"prompt_tokens": 1800, "completion_tokens": 12}})
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *a):
        pass


class FakeClaude(FakeService):
    def send_stream(self, pieces, stop_reason="end_turn"):   # Anthropic Messages format
        self.event({"type": "message_start", "message": {
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5", "content": [],
            "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1800, "output_tokens": 0}}},
            "message_start")
        self.event({"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
                   "content_block_start")
        for i, piece in enumerate(pieces):
            self.event({"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": piece}},
                       "content_block_delta")
            if i == 0 and type(self).gate:
                type(self).gate.wait(5)
        self.event({"type": "content_block_stop", "index": 0}, "content_block_stop")
        self.event({"type": "message_delta", "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                    "usage": {"output_tokens": 12}}, "message_delta")
        self.event({"type": "message_stop"}, "message_stop")


class Served(unittest.TestCase):
    def serve(self, handler=FakeService, script=None, gate=None):
        cls = type("Scripted", (handler,), {"script": script or [("ok", LINE)], "seen": [], "gate": gate, "asked": [], "pulls": [], "unloads": [], "pull_fails": False,
                                            "pulled": ["gemma4:12b"], "loaded": {"gemma4:12b": 8192}})
        srv = ThreadingHTTPServer(("127.0.0.1", 0), cls)
        threading.Thread(target=srv.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_address[1]}", cls

    def hosted(self, service, script=None, model=None, gate=None):
        url, fake = self.serve(FakeService, script, gate)
        return HostedChatProvider(service, api_key=KEY, model=model, base_url=url + "/v1", timeout=5), fake

    def kind(self, provider):
        with self.assertRaises(ProviderError) as cm:
            list(provider.stream(request_for()))
        self.assertNotIn(KEY, str(cm.exception) + json.dumps(cm.exception.to_dict()) + cm.exception.detail)
        return cm.exception.kind


def oai_error(message, code=None, type_=None):
    return {"error": {"message": message, "type": type_, "code": code}}


class OpenAIAndGrok(Served):
    def test_openai_streams_with_the_players_key(self):
        p, fake = self.hosted("openai", model="best")
        self.assertEqual("".join(p.stream(request_for())), "".join(LINE))
        seen = fake.seen[0]
        self.assertEqual(seen["path"], "/v1/chat/completions")
        self.assertEqual(seen["headers"]["authorization"], f"Bearer {KEY}")
        body = seen["body"]
        self.assertEqual(body["model"], "gpt-6.2-sol")
        self.assertTrue(body["stream"])
        self.assertEqual(body["reasoning_effort"], "low")
        self.assertGreater(body["max_completion_tokens"], 400)
        for rejected in ("temperature", "stop", "max_tokens", "cache_prompt"):
            self.assertNotIn(rejected, body)
        self.assertEqual(body["messages"][0]["role"], "system")
        self.assertEqual(p.last_usage["prompt_tokens"], 1800)

    def test_the_default_is_the_cheap_model_and_it_does_not_think(self):
        p, fake = self.hosted("openai")
        list(p.stream(request_for()))
        self.assertEqual(fake.seen[0]["body"]["model"], "gpt-6-luna")
        self.assertEqual(fake.seen[0]["body"]["reasoning_effort"], "none")
        self.assertEqual(fake.seen[0]["body"]["max_completion_tokens"], 400)

    def test_grok_keeps_a_game_on_one_cache(self):
        p, fake = self.hosted("grok")
        r = request_for()
        list(p.stream(r)), list(p.stream(r))
        self.assertEqual(fake.seen[0]["body"]["model"], "grok-4.20-0309-non-reasoning")
        self.assertNotIn("reasoning_effort", fake.seen[0]["body"])
        ids = {s["headers"]["x-grok-conv-id"] for s in fake.seen}
        self.assertEqual(len(ids), 1)
        self.assertEqual(ids.pop(), f"nocturne-{r['game']}-lucia")
        state = GameState()
        e = Engine(None, state)
        self.assertNotIn(state.token, build_request("lucia", state, "Hello.", e.resolve("lucia", "Hello."))["game"])
        self.assertNotIn("stream_options", fake.seen[0]["body"])

    def test_the_first_word_arrives_before_the_reply_is_finished(self):
        gate = threading.Event()
        p, _ = self.hosted("openai", gate=gate)
        stream = p.stream(request_for())
        self.assertEqual(next(stream), LINE[0])      # the service is still holding the rest
        gate.set()
        self.assertEqual("".join(stream), "".join(LINE[1:]))

    def test_every_failure_has_a_kind(self):
        cases = [
            ("openai", (401, oai_error("Incorrect API key provided", "invalid_api_key")), "bad_key"),
            ("openai", (429, oai_error("You exceeded your current quota", "insufficient_quota")), "no_credit"),
            ("openai", (429, oai_error("Rate limit reached", "rate_limit_exceeded"), {"Retry-After": "30"}), "rate_limited"),
            ("openai", (404, oai_error("The model does not exist", "model_not_found")), "model_gone"),
            ("openai", (403, oai_error("Country not supported", "unsupported_country_region_territory")), "blocked"),
            ("openai", (400, oai_error("Unsupported parameter", "unsupported_parameter")), "bad_request"),
            ("openai", (503, oai_error("Overloaded")), "busy"),
            ("grok", (400, {"code": "Client specified an invalid argument", "error": "Incorrect API key provided: xa***"}), "bad_key"),
            ("grok", (403, {"code": "The caller does not have permission", "error": "Your team has no credits yet."}), "no_credit"),
            ("grok", (403, {"code": "The caller does not have permission", "error": "Model access denied."}), "blocked"),
            ("grok", (429, {"code": "Some resource has been exhausted", "error": "Too many requests"}), "rate_limited"),
        ]
        for service, step, kind in cases:
            with self.subTest(service=service, status=step[0], kind=kind):
                p, _ = self.hosted(service, [step])
                self.assertEqual(self.kind(p), kind)

    def test_gemini_free_allowance(self):
        p, fake = self.hosted("gemini")
        self.assertEqual("".join(p.stream(request_for())), "".join(LINE))
        self.assertEqual(fake.seen[0]["body"]["model"], "gemini-3.5-flash-lite")
        self.assertEqual(fake.seen[0]["headers"]["authorization"], f"Bearer {KEY}")
        google = lambda code, status, msg: [{"error": {"code": code, "status": status, "message": msg}}]
        cases = [
            ((400, google(400, "INVALID_ARGUMENT", "Please pass a valid API key")), "bad_key"),
            ((429, google(429, "RESOURCE_EXHAUSTED", "You exceeded your current quota. Quota exceeded for metric: "
                          "generate_content_free_tier_requests, limit: 500, quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier")),
             "daily_limit"),
            ((429, google(429, "RESOURCE_EXHAUSTED", "You exceeded your current quota. "
                          "quotaId: GenerateRequestsPerMinutePerProjectPerModel-FreeTier"), {"Retry-After": "40"}), "rate_limited"),
            ((404, google(404, "NOT_FOUND", "models/gemini-x is not found")), "model_gone"),
            ((403, google(403, "PERMISSION_DENIED", "not available in your country")), "blocked"),
        ]
        for step, kind in cases:
            with self.subTest(kind=kind):
                p, _ = self.hosted("gemini", [step])
                self.assertEqual(self.kind(p), kind)
        paid, _ = self.hosted("gemini", [cases[2][0]], model="best")     # "quota" is not "out of credit" at Google
        self.assertEqual(self.kind(paid), "rate_limited")
        # Google reports a failure inside a stream with a word for a status, not a number.
        p, _ = self.hosted("gemini", [("ok", [], {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                                                           "message": "quotaId: GenerateRequestsPerDayPerProject"}})])
        self.assertEqual(self.kind(p), "daily_limit")

    def test_the_key_is_never_carried_to_another_address(self):
        other_url, other = self.serve()
        p, first = self.hosted("grok", [(302, {}, {"Location": other_url + "/v1/chat/completions"})])
        self.assertEqual(self.kind(p), "bad_request")
        self.assertEqual(len(first.seen), 1)
        self.assertEqual(other.seen, [])                # the redirect was not followed
        for url in ("http://example.com/v1", "ftp://127.0.0.1/v1"):
            plain = HostedChatProvider("grok", api_key=KEY, base_url=url)
            self.assertEqual(self.kind(plain), "bad_request")

    def test_a_service_that_echoes_the_key_does_not_leak_it_to_the_game(self):
        p, _ = self.hosted("openai", [(401, oai_error(f"Incorrect API key provided: {KEY}", "invalid_api_key"))])
        with self.assertRaises(ProviderError) as cm:
            list(p.stream(request_for()))
        self.assertNotIn(KEY, json.dumps(cm.exception.to_dict()) + str(cm.exception))

    def test_odd_replies_are_still_one_of_our_errors(self):
        for tail in ([1, 2], "text", {"error": "plain words"}):
            p, _ = self.hosted("openai", [("ok", [], tail)])
            self.assertIn(self.kind(p), ("busy", "bad_request"))

    def test_a_brief_slow_down_is_retried_once_before_the_first_word(self):
        p, fake = self.hosted("openai", [(429, oai_error("slow down", "rate_limit_exceeded"), {"Retry-After": "0"}),
                                         ("ok", LINE)])
        self.assertEqual("".join(p.stream(request_for())), "".join(LINE))
        self.assertEqual(len(fake.seen), 2)

    def test_a_long_slow_down_and_a_bad_key_are_not_retried(self):
        for step in [(429, oai_error("slow down", "rate_limit_exceeded"), {"Retry-After": "30"}),
                     (401, oai_error("bad", "invalid_api_key"))]:
            p, fake = self.hosted("openai", [step, ("ok", LINE)])
            self.kind(p)
            self.assertEqual(len(fake.seen), 1)

    def test_a_service_that_keeps_failing_gives_up_after_two_tries(self):
        p, fake = self.hosted("openai", [(500, oai_error("boom"))])
        self.assertEqual(self.kind(p), "busy")
        self.assertEqual(len(fake.seen), 2)

    def test_trouble_after_the_first_word_is_never_retried(self):
        p, fake = self.hosted("openai", [("ok", LINE[:1], {"error": {"message": "bad", "code": "invalid_api_key", "status": 401}})])
        stream = p.stream(request_for())
        self.assertEqual(next(stream), LINE[0])
        with self.assertRaises(ProviderError) as cm:
            list(stream)
        self.assertFalse(cm.exception.setup)            # the key worked a moment ago
        self.assertEqual(len(fake.seen), 1)

    def test_filtered_reply_is_declined(self):
        p, _ = self.hosted("openai", [("ok", LINE[:1], {"choices": [{"delta": {}, "finish_reason": "content_filter"}]})])
        self.assertEqual(self.kind(p), "declined")

    def test_no_connection(self):
        p = HostedChatProvider("grok", api_key=KEY, base_url="http://127.0.0.1:9/v1", timeout=REFUSED_TIMEOUT)
        self.assertEqual(self.kind(p), "offline")

    def test_no_key_never_calls_the_service(self):
        url, fake = self.serve()
        p = HostedChatProvider("openai", api_key="", base_url=url + "/v1")
        self.assertEqual(self.kind(p), "no_key")
        self.assertEqual(fake.seen, [])

    def test_the_llama_cpp_route_reports_the_same_kinds(self):
        self.assertEqual(self.kind(make("llamacpp", base_url="http://127.0.0.1:9/v1", timeout=REFUSED_TIMEOUT)), "offline")


def claude_error(type_, message="no", details=None):
    err = {"type": type_, "message": message}
    if details:
        err["details"] = details
    return {"type": "error", "error": err, "request_id": "req_1"}


@unittest.skipUnless(HAVE_SDK, "pip install anthropic")
class Claude(Served):
    def claude(self, script=None, model=None, gate=None, retries=0):
        url, fake = self.serve(FakeClaude, script, gate)
        return make("claude", api_key=KEY, model=model, base_url=url, timeout=5, max_retries=retries), fake

    def test_streams_with_the_players_key(self):
        p, fake = self.claude(model="best")
        self.assertEqual("".join(p.stream(request_for())), "".join(LINE))
        seen = fake.seen[0]
        self.assertTrue(seen["path"].startswith("/v1/messages"))
        self.assertEqual(seen["headers"]["authorization"], f"Bearer {KEY}")
        body = seen["body"]
        self.assertEqual(body["model"], "claude-opus-5-5")
        self.assertTrue(body["stream"])
        self.assertEqual(body["output_config"], {"effort": "low"})
        self.assertEqual(body["fallbacks"], "default")
        self.assertIn("server-side-fallback", seen["headers"]["anthropic-beta"])
        self.assertTrue(all(b["cache_control"] == {"type": "ephemeral"} for b in body["system"]))
        for rejected in ("temperature", "top_p", "thinking", "stop_sequences"):
            self.assertNotIn(rejected, body)
        self.assertEqual(p.last_usage.output_tokens, 12)

    def test_the_default_is_the_cheap_model_and_takes_no_fallback_setting(self):
        p, fake = self.claude()
        list(p.stream(request_for()))
        self.assertEqual(fake.seen[0]["body"]["model"], "claude-haiku-5-5")
        self.assertNotIn("fallbacks", fake.seen[0]["body"])
        self.assertNotIn("anthropic-beta", fake.seen[0]["headers"])

    def test_the_first_word_arrives_before_the_reply_is_finished(self):
        gate = threading.Event()
        p, _ = self.claude(gate=gate)
        stream = p.stream(request_for())
        self.assertEqual(next(stream), LINE[0])
        gate.set()
        self.assertEqual("".join(stream), "".join(LINE[1:]))

    def test_every_failure_has_a_kind(self):
        cases = [
            ((401, claude_error("authentication_error")), "bad_key"),
            ((402, claude_error("billing_error")), "no_credit"),
            ((403, claude_error("permission_error")), "blocked"),
            ((404, claude_error("not_found_error")), "model_gone"),
            ((429, claude_error("rate_limit_error"), {"retry-after": "7"}), "rate_limited"),
            ((429, claude_error("rate_limit_error", details={"error_code": "enforced_spend_limit_reached"})), "no_credit"),
            ((529, claude_error("overloaded_error")), "busy"),
            ((500, claude_error("api_error")), "busy"),
            ((400, claude_error("invalid_request_error")), "bad_request"),
        ]
        for step, kind in cases:
            with self.subTest(status=step[0], kind=kind):
                p, _ = self.claude([step])
                self.assertEqual(self.kind(p), kind)

    def test_the_shipped_setting_retries_once_and_only_briefly(self):
        url, fake = self.serve(FakeClaude, [(429, claude_error("rate_limit_error"), {"retry-after": "0"}), ("ok", LINE)])
        p = make("claude", api_key=KEY, base_url=url, timeout=5)        # no max_retries: the default
        self.assertEqual(p.client.max_retries, 0)
        self.assertEqual("".join(p.stream(request_for())), "".join(LINE))
        self.assertEqual(len(fake.seen), 2)
        url, fake = self.serve(FakeClaude, [(429, claude_error("rate_limit_error"), {"retry-after": "30"}), ("ok", LINE)])
        self.assertEqual(self.kind(make("claude", api_key=KEY, base_url=url, timeout=5)), "rate_limited")
        self.assertEqual(len(fake.seen), 1)
        url, fake = self.serve(FakeClaude, [(401, claude_error("authentication_error")), ("ok", LINE)])
        self.assertEqual(self.kind(make("claude", api_key=KEY, base_url=url, timeout=5)), "bad_key")
        self.assertEqual(len(fake.seen), 1)

    def test_slow_down_carries_the_wait(self):
        p, _ = self.claude([(429, claude_error("rate_limit_error"), {"retry-after": "7"})])
        with self.assertRaises(ProviderError) as cm:
            list(p.stream(request_for()))
        self.assertEqual(cm.exception.to_dict()["retry_after_s"], 7.0)

    def test_a_declined_line_is_reported(self):
        p, _ = self.claude([("ok", LINE[:1], "refusal")])
        self.assertEqual(self.kind(p), "declined")

    def test_no_connection(self):
        p = make("claude", api_key=KEY, base_url="http://127.0.0.1:9", timeout=REFUSED_TIMEOUT, max_retries=0)
        self.assertEqual(self.kind(p), "offline")

    def test_a_players_key_only_ever_goes_to_anthropic(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_BASE_URL": "https://somewhere-else.example"}):
            p = make("claude", api_key=KEY)
        self.assertEqual(str(p.client.base_url).rstrip("/"), "https://api.anthropic.com")


class Broken:
    """A provider that fails the same way every time."""
    def __init__(self, kind, after=None):
        self.kind, self.after, self.calls = kind, after, 0

    def stream(self, request):
        self.calls += 1
        if self.after:
            yield self.after
        raise ProviderError(self.kind, "Grok")


class EngineWithAFailingService(unittest.TestCase):
    def test_a_setup_problem_takes_the_turn_back(self):
        for kind in SETUP:
            with self.subTest(kind=kind):
                e = Engine(Broken(kind))
                e.grant("T1")
                held = e.state.suspects["lucia"]                    # others keep this object across turns
                before = json.dumps(e.state.to_dict(), sort_keys=True)
                r = e.say("lucia", "Explain this.", ["T1"])        # would have cracked her
                self.assertIs(e.state.suspects["lucia"], held)
                self.assertIn("premise", r)
                self.assertIn("register", r)
                types = [ev["type"] for ev in r["events"]]
                self.assertEqual(types, ["beat", "problem", "done"])
                self.assertTrue(r["void"])
                self.assertEqual(r["spoken"], "")
                self.assertEqual(json.dumps(e.state.to_dict(), sort_keys=True), before)
                problem = r["events"][1]
                self.assertEqual(problem["kind"], kind)
                self.assertIn(problem["action"], ("settings", "retry"))
                self.assertTrue(problem["title"] and problem["message"])

    def test_the_same_question_works_once_the_key_is_fixed(self):
        e = Engine(Broken("bad_key"))
        e.grant("T1")
        e.say("lucia", "Explain this.", ["T1"])
        e.provider = make("mock")
        r = e.say("lucia", "Explain this.", ["T1"])
        self.assertEqual(r["beat"], "crack")
        self.assertIn("STUDY_OPEN", r["reveals"])

    def test_passing_trouble_is_covered_in_character(self):
        for kind in ("rate_limited", "busy", "timeout", "declined"):
            with self.subTest(kind=kind):
                e = Engine(Broken(kind))
                r = e.say("lucia", "Where were you at a quarter to eleven?")
                self.assertTrue(r["spoken"])                        # a written line, not silence
                self.assertNotIn("void", r)
                self.assertIn("problem", [ev["type"] for ev in r["events"]])
                self.assertEqual(len(e.state.suspects["lucia"].history), 1)

    def test_trouble_after_speech_has_started_keeps_what_was_said(self):
        e = Engine(Broken("offline", after="I was on the terrace. "))
        r = e.say("lucia", "Where were you?")
        self.assertNotIn("void", r)                     # she had begun: the turn stands
        self.assertTrue(r["spoken"])
        self.assertEqual(len(e.state.suspects["lucia"].history), 1)

    def test_an_accusation_the_judge_never_heard_is_not_counted(self):
        from tests.test_case_loop import TRUTH as TRUE_ACCUSATION, full
        for kind in SETUP:
            e = full(judge=Broken(kind))
            v = e.accuse("enzo", TRUE_ACCUSATION)
            self.assertFalse(v["ok"])
            self.assertEqual(v["problem"]["kind"], kind)
            self.assertEqual(e.state.accusations, [])               # not one of the player's attempts
            self.assertEqual(e.judge.calls, 1)                      # and not asked a pointless second time
        e = full(judge=Broken("busy"))                                   # passing trouble: the rules still decide
        self.assertTrue(e.accuse("enzo", TRUE_ACCUSATION)["ok"])

    def test_every_kind_has_words_a_player_can_act_on(self):
        for kind, (title, message) in TEXT.items():
            e = ProviderError(kind, "Grok")
            self.assertLess(len(e.title), 40)
            self.assertLess(len(e.message), 140)
            self.assertNotIn("{", e.message)
            for jargon in ("401", "429", "token", "API", "HTTP", "quota"):
                self.assertNotIn(jargon, title + message)


class FakeAdvapi:
    """Stands in for the four Windows Credential Manager calls."""
    def __init__(self):
        self.vault, self.error, self.freed = {}, 0, 0

    def CredWriteW(self, ref, flags):
        c = ref._obj
        assert c.Type == keystore.CRED_TYPE_GENERIC and c.Persist == keystore.CRED_PERSIST_LOCAL_MACHINE
        self.vault[c.TargetName] = bytes(c.CredentialBlob[:c.CredentialBlobSize])
        return 1

    def CredReadW(self, target, type_, flags, ref):
        if target not in self.vault:
            self.error = keystore.ERROR_NOT_FOUND
            return 0
        blob = self.vault[target]
        self._buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
        self._cred = keystore._CREDENTIALW(CredentialBlobSize=len(blob), CredentialBlob=self._buf)
        ref._obj.contents = self._cred
        return 1

    def CredDeleteW(self, target, type_, flags):
        if target not in self.vault:
            self.error = keystore.ERROR_NOT_FOUND
            return 0
        del self.vault[target]
        return 1

    def CredFree(self, p):
        self.freed += 1


class KeyStorage(unittest.TestCase):
    def test_windows_vault_round_trip(self):
        api = FakeAdvapi()
        store = keystore.WindowsCredentialStore(advapi32=api, last_error=lambda: api.error)
        self.assertIsNone(store.get("grok"))
        store.set("grok", KEY)
        self.assertEqual(list(api.vault), ["Nocturne AI key (grok)"])
        self.assertEqual(store.get("grok"), KEY)
        self.assertEqual(api.freed, 1)                  # Windows' copy is handed back
        self.assertIsNone(store.get("claude"))          # one entry per service
        store.delete("grok")
        store.delete("grok")                            # removing a missing key is not an error
        self.assertIsNone(store.get("grok"))

    @unittest.skipIf(os.name == "nt", "Windows has no owner-only file mode; the game uses Credential Manager there")
    def test_development_file_is_owner_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "keys.json"
            keystore.FileStore(path).set("grok", KEY)
            if os.name == "posix":      # Windows has no owner-only file mode; there the key lives in Credential Manager
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(keystore.FileStore(path).get("grok"), KEY)

    def test_pasted_keys_are_tidied_or_refused(self):
        self.assertEqual(keystore.clean_key(f'  "{KEY}"\n'), KEY)
        for bad in ("", "   ", "two words", "line\nbreak", "x" * 501, "clé-secrète-0123456789"):
            with self.assertRaises(ValueError):
                keystore.clean_key(bad)

    def test_hint_shows_four_characters_at_most(self):
        self.assertEqual(keystore.hint(KEY), "····cdef")
        self.assertEqual(keystore.hint("short"), "saved")
        self.assertEqual(keystore.hint(None), "")


class Settings(Served):
    def ai(self, factory=None):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "ai_settings.json"
        self.store = keystore.MemoryStore()
        return PlayerAI(store=self.store, settings_path=self.path, factory=factory or make)

    def pointed_at(self, url):
        def factory(name, **kw):
            if name == "claude":
                return make(name, base_url=url, max_retries=0, **kw)
            if name == "local":             # Ollama's own address has no /v1
                return make(name, base_url=url, **kw)
            return make(name, base_url=url + "/v1", **kw) if name != "mock" else make(name)
        return factory

    def test_first_launch_with_nothing_set_up(self):
        ai = self.ai(lambda name, **kw: make(name, base_url="http://127.0.0.1:9", timeout=REFUSED_TIMEOUT, **kw))
        self.assertFalse(ai.ready)                              # so the key prompt is shown
        self.assertEqual((ai.options()["service"], ai.options()["using"]), (None, "local"))
        r = Engine(ai).say("lucia", "Good evening.")            # no key and no AI on this PC
        self.assertTrue(r["void"])
        problem = r["events"][1]                                # the card names what is missing: Ollama
        self.assertEqual((problem["kind"], problem["action"]), ("local_off", "settings"))
        self.assertIn("Set up the free AI", problem["message"])
        self.assertIn("key", problem["message"])

    def test_with_no_key_the_game_falls_back_to_the_ai_on_this_pc(self):
        url, fake = self.serve()
        ai = self.ai(self.pointed_at(url))
        r = Engine(ai).say("lucia", "What did you drink tonight?")
        self.assertEqual(r["spoken"], "Campari soda at dinner.")
        self.assertNotIn("authorization", fake.seen[0]["headers"])      # the on-device route, no key
        self.assertEqual((fake.seen[0]["path"], fake.seen[0]["body"]["model"]), ("/api/chat", "gemma4:12b"))
        ai.save("openai", KEY)                                  # a key, once saved, takes over
        Engine(ai).say("lucia", "What did you drink tonight?")
        self.assertEqual(fake.seen[-1]["body"]["model"], "gpt-6-luna")
        ai.forget("openai")                                     # and removing it falls back again
        self.assertEqual(ai.using, "local")
        ai.provider()._warming.join(5)                          # the key let the model go; it is loaded again
        Engine(ai).say("lucia", "What did you drink tonight?")
        self.assertEqual(fake.seen[-1]["path"], "/api/chat")

    def test_test_then_save_then_play(self):
        url, fake = self.serve()
        ai = self.ai(self.pointed_at(url))
        tried = ai.test("grok", f"  {KEY}\n".replace("sk-", "xai-"))
        self.assertTrue(tried["ok"])
        self.assertEqual(tried["model"], "grok-4.20-0309-non-reasoning")
        self.assertGreaterEqual(tried["first_word_ms"], 0)
        self.assertFalse(ai.ready)                              # testing saves nothing
        ai.save("grok", KEY.replace("sk-", "xai-"), "best")
        self.assertTrue(ai.ready)
        r = Engine(ai).say("lucia", "What did you drink tonight?")
        self.assertEqual(r["spoken"], "Campari soda at dinner.")
        self.assertEqual(fake.seen[-1]["body"]["model"], "grok-4.7")

    def test_nothing_the_screen_reads_holds_the_key(self):
        ai = self.ai()
        ai.save("openai", KEY)
        self.assertNotIn(KEY, json.dumps(ai.options()))
        self.assertNotIn(KEY, self.path.read_text())
        self.assertEqual(json.loads(self.path.read_text()), {"service": "openai", "models": {}})
        entry = next(s for s in ai.options()["services"] if s["id"] == "openai")
        self.assertTrue(entry["has_key"])
        self.assertEqual(entry["key_hint"], "····cdef")

    def test_choices_survive_a_restart_and_keys_stay_per_service(self):
        ai = self.ai()
        ai.save("openai", KEY, "fast")
        ai.save("grok", "xai-0123456789abcdef")
        again = PlayerAI(store=self.store, settings_path=self.path)
        self.assertEqual((again.service, again.model_choice("openai")), ("grok", "fast"))
        again.select("openai")
        self.assertTrue(again.ready)
        again.forget("openai")
        self.assertFalse(again.ready)
        self.assertEqual(self.store.get("grok"), "xai-0123456789abcdef")

    def test_a_bad_key_is_explained_before_it_is_saved(self):
        url, _ = self.serve(script=[(401, oai_error("no", "invalid_api_key"))])
        ai = self.ai(self.pointed_at(url))
        tried = ai.test("openai", KEY)
        self.assertEqual((tried["ok"], tried["problem"]["kind"]), (False, "bad_key"))
        self.assertNotIn(KEY, json.dumps(tried))

    def test_a_key_pasted_under_the_wrong_service_is_caught_without_a_call(self):
        url, fake = self.serve()
        ai = self.ai(self.pointed_at(url))
        for service, key, named in [("openai", "sk-ant-api03-0123456789", "Claude"), ("grok", KEY, "OpenAI"),
                                    ("claude", "xai-0123456789abcdef", "Grok"),
                                    ("openai", "AIzaSy0123456789abcdef", "Gemini")]:
            tried = ai.test(service, key)
            self.assertFalse(tried["ok"])
            self.assertIn(named, tried["problem"]["message"])
        self.assertEqual(fake.seen, [])
        self.assertTrue(ai.test("openai", "sk-proj-0123456789abcdef")["ok"])

    def test_garbage_and_unknown_services_are_refused(self):
        ai = self.ai()
        self.assertFalse(ai.test("openai", "not a key")["ok"])
        self.assertEqual(ai.test("openai")["problem"]["kind"], "no_key")
        with self.assertRaises(ValueError):
            ai.save("copilot", KEY)
        with self.assertRaises(ValueError):
            ai.save("openai", "two words")
        with self.assertRaises(ValueError):
            ai.select("openai", "gpt-9")

    def test_a_missing_part_of_the_game_is_a_card_not_a_crash(self):
        def factory(name, **kw):
            raise RuntimeError("The Claude provider needs the SDK: pip install anthropic")
        ai = self.ai(factory)
        tried = ai.test("claude", "sk-ant-api03-0123456789")
        self.assertEqual((tried["ok"], tried["problem"]["kind"]), (False, "bad_request"))
        self.store.set("claude", "sk-ant-api03-0123456789")
        ai.select("claude")
        r = Engine(ai).say("lucia", "Good evening.")
        self.assertIn("problem", [ev["type"] for ev in r["events"]])

    def test_a_bad_model_choice_saves_nothing(self):
        ai = self.ai()
        with self.assertRaises(ValueError):
            ai.save("openai", KEY, "gpt-9")
        self.assertIsNone(self.store.get("openai"))
        with self.assertRaises(ValueError):
            ai.forget("copilot")
        self.path.write_text("[1, 2]")
        self.assertFalse(PlayerAI(store=self.store, settings_path=self.path).ready)

    def test_the_on_device_fallback_needs_no_key(self):
        ai = self.ai()
        ai.select("local")
        self.assertTrue(ai.ready)

    @unittest.skipUnless(HAVE_SDK, "pip install anthropic")
    def test_claude_through_settings(self):
        url, fake = self.serve(FakeClaude)
        ai = self.ai(self.pointed_at(url))
        self.assertTrue(ai.test("claude", "sk-ant-api03-0123456789")["ok"])
        self.assertEqual(fake.seen[0]["headers"]["authorization"], "Bearer sk-ant-api03-0123456789")

    def test_check_times_the_first_word(self):
        class Slow:
            model = "m"

            def stream(self, request):
                time.sleep(0.05)
                yield "ready"
        result = check(Slow())
        self.assertTrue(result["ok"])
        self.assertGreaterEqual(result["first_word_ms"], 40)


class SettingsOverTheGameServer(Served):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store = keystore.MemoryStore()
        fake_url, self.fake = self.serve()

        def factory(name, **kw):
            return make(name, base_url=fake_url + ("" if name == "local" else "/v1"), **kw)
        server.PROVIDER = PlayerAI(store=self.store, settings_path=Path(d.name) / "s.json", factory=factory)
        server.GAMES = {}
        self.url, _ = self.serve(server.Handler)
        self.url = self.url    # the Handler subclass shares the module's PROVIDER

    def call(self, path, body=None, headers=None):
        req = urllib.request.Request(self.url + path, data=None if body is None else json.dumps(body).encode(),
                                     headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                text = resp.read().decode()
                code = resp.status
        except urllib.error.HTTPError as e:
            text, code = e.read().decode(), e.code
        self.assertNotIn(KEY, text)
        return code, [json.loads(line) for line in text.splitlines() if line]

    def serve(self, handler=FakeService, script=None, gate=None):
        if handler is server.Handler:
            srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            threading.Thread(target=srv.serve_forever, args=(0.02,), daemon=True).start()
            self.addCleanup(srv.server_close)
            self.addCleanup(srv.shutdown)
            return f"http://127.0.0.1:{srv.server_address[1]}", handler
        return super().serve(handler, script, gate)

    def test_first_launch_to_first_answer(self):
        code, (options,) = self.call("/ai")
        self.assertEqual((code, options["ready"]), (200, False))
        self.assertEqual([s["id"] for s in options["services"]], ["claude", "openai", "grok", "gemini"])

        self.assertEqual(options["using"], "local")             # skipping the prompt: the AI on this PC
        _, events = self.call("/turn", {"game": "g", "suspect": "lucia", "text": "What did you drink tonight?"})
        self.assertEqual([e["text"] for e in events if e["type"] == "speech"], ["Campari soda at dinner."])
        self.assertNotIn("authorization", self.fake.seen[-1]["headers"])

        self.assertTrue(self.call("/ai/test", {"service": "openai", "key": KEY})[1][0]["ok"])
        code, (saved,) = self.call("/ai/save", {"service": "openai", "key": KEY, "model": "fast"})
        self.assertEqual((code, saved["ready"], saved["service"]), (200, True, "openai"))
        self.assertEqual(self.store.get("openai"), KEY)

        _, events = self.call("/turn", {"game": "g", "suspect": "lucia", "text": "What did you drink tonight?"})
        self.assertEqual([e["text"] for e in events if e["type"] == "speech"], ["Campari soda at dinner."])
        self.assertEqual(self.fake.seen[-1]["headers"]["authorization"], f"Bearer {KEY}")

        self.call("/ai/forget", {"service": "openai"})
        self.assertFalse(self.call("/ai")[1][0]["ready"])

    def test_bad_input_is_a_plain_refusal(self):
        self.assertEqual(self.call("/ai/save", {"service": "copilot", "key": KEY})[0], 400)
        self.assertEqual(self.call("/ai/save", {"service": "openai", "key": "two words"})[0], 400)
        self.assertEqual(self.call("/ai/save", {"key": KEY})[0], 400)
        self.assertEqual(self.call("/ai/nothing", {})[0], 404)

    def test_web_pages_cannot_reach_the_server(self):
        self.store.set("openai", KEY)
        self.assertEqual(self.call("/ai", headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.call("/ai/forget", {"service": "openai"}, {"Origin": "http://127.0.0.1"})[0], 403)
        self.assertEqual(self.call("/ai/forget", {"service": "openai"}, {"Host": "evil.example"})[0], 403)
        self.assertEqual(self.call("/state", headers={"Host": "evil.example:8765"})[0], 403)
        self.assertEqual(self.call("/ai", headers={"Sec-Fetch-Site": "cross-site"})[0], 403)   # a browser GET
        self.assertEqual(self.store.get("openai"), KEY)

    def test_a_fixed_provider_has_no_settings(self):
        server.PROVIDER = make("mock")
        self.assertEqual(self.call("/ai")[0], 409)


class CatalogAndCost(unittest.TestCase):
    def test_every_service_offers_exactly_best_and_fast_with_prices(self):
        for sid, svc in catalog.SERVICES.items():
            self.assertEqual(set(svc["models"]), {"best", "fast"})
            self.assertEqual(svc["default"], "fast")        # D13: nobody pays a dollar a game by accident
            self.assertTrue(svc["key_page"].startswith("https://"))
            for m in svc["models"].values():
                price_in, cached, out = m["price"]
                self.assertTrue(0 < cached < price_in < out)

    def test_old_names_still_work(self):
        self.assertEqual(catalog.model("anthropic")["id"], "claude-haiku-5-5")
        self.assertEqual(catalog.model("anthropic", "best")["id"], "claude-opus-5-5")
        self.assertEqual(catalog.model("xai", "fast")["id"], "grok-4.20-0309-non-reasoning")
        self.assertEqual(catalog.model("openai", "some-new-model")["id"], "some-new-model")
        with self.assertRaises(ValueError):
            catalog.service("copilot")

    def test_estimates_behave(self):
        for sid in catalog.SERVICES:
            best, fast = cost.estimate(sid, "best"), cost.estimate(sid, "fast")
            heavy = cost.estimate(sid, "best", "heavy")
            self.assertGreater(best["expected_usd"], fast["expected_usd"])
            self.assertGreater(heavy["expected_usd"], best["expected_usd"])
            self.assertGreaterEqual(best["no_cache_usd"], best["expected_usd"])
        self.assertTrue(1000 < cost.fixed_prompt_tokens() < 6000)

    def test_the_spec_shows_the_current_figures(self):
        spec = (ROOT / "docs" / "AI_KEY_SETUP.md").read_text(encoding="utf-8")
        self.assertIn(cost.table(), spec, "run python -m tools.suspect_brain.cost and paste the table into the spec")
        for svc in catalog.SERVICES.values():
            for m in svc["models"].values():
                self.assertIn(m["id"], spec)
        for title, message in TEXT.values():
            self.assertIn(title, spec)
            self.assertIn(message.replace("{service}", "[service]"), spec)


if __name__ == "__main__":
    unittest.main()
