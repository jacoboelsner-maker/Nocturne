"""A small local web server, so the Unreal game (or anything else) can use the
brain without knowing Python. It listens on this PC only.

    python -m tools.suspect_brain.server --provider local --port 8765

    POST /turn     {"game": "g1", "suspect": "lucia", "text": "...", "present": ["C09"]}
                   answers with one JSON event per line, as they happen
    POST /observe  {"game": "g1", "item": "C05"}
    POST /link     {"game": "g1", "a": "E1", "b": "C16"}
    POST /accuse   {"game": "g1", "accused": "enzo", "text": "...", "attached": ["C12"]}
    POST /give     {"game": "g1", "items": ["T1"]}          (stubs for M4)
    GET  /state?game=g1                                      the save-game data

With `--provider player` (the default) it also serves the first-launch key
prompt and the Settings screen (docs/AI_KEY_SETUP.md):

    GET  /ai                     services, models, costs, which has a key saved
    POST /ai/test    {"service": "grok", "key": "xai-...", "model": "best"}
                     tries a typed key without saving it; with no "key", tries the saved one
    POST /ai/save    {"service": "grok", "key": "xai-...", "model": "best"}
    POST /ai/select  {"service": "grok", "model": "fast"}    ("local" = the on-device fallback)
    POST /ai/forget  {"service": "grok"}

No reply ever contains a key, or words the guard stopped a suspect from saying:
a `guard` event names the rule and its severity only, and /state leaves the QA
log out. QA reads both in process (engine.state.suspects[...].guard_log).
/accuse answers with the outcome only, never which parts of the case landed. Requests that come from a web page are refused,
so a site open in the player's browser cannot reach this server.

How the shipped game hosts this (a bundled helper program, or the same logic
ported into the game) is open; the event format is the contract either way.
"""
import argparse
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import Engine, bridge, bridge_ui, case_data as case
from .settings import Settings
from .hints import Hints
from .player_ai import PlayerAI
from .providers import make

GAMES: dict = {}
PROVIDER = None
PROVIDER_NAME = ""
TEST_ROUTES = False                 # --test: /give is answered. For the automated tests; a released game never passes it.
STUBS: list = []                    # M4 only: items every new game starts with (--stub). Must not ship.
HINTS = None                        # which teaching lines this player has seen (hints.py); made on first use
SETTINGS = None                     # the player's settings (settings.py); made on first use
MAX_BODY = 64 * 1024
MAX_GAMES = 8                       # the game plays one night at a time; old ones are dropped, oldest first
BP_READS = ("/bp/notebook", "/bp/items", "/bp/entries", "/bp/shown", "/bp/case")       # they show a night, and change nothing
ACCUSE_LOCK = threading.Lock()      # one accusation at a time: the retry limit must hold


def fault_kind(text: str) -> str:
    """The kind of a fault, without its message, which is free text: 'ValueError: ...' becomes
    'ValueError', 'voice pipeline: OSError: ...' becomes 'voice pipeline: OSError'. A service
    problem keeps its kind ('ProviderError: bad_key'): the game needs it."""
    m = re.match(r"((?:voice pipeline: )?)(ProviderError: \w+|\w+)", text)
    return m.group(0) if m else "fault"


def for_the_game(event: dict) -> dict:
    """An event as the game may see it. Words the guard stopped never leave this
    process: they stay in the engine's QA log (state.suspects[...].guard_log),
    which /state leaves out too."""
    event = {k: v for k, v in event.items() if k != "raw"}
    for key in ("error", "fault", "voice_error"):
        if isinstance(event.get(key), str):
            event[key] = fault_kind(event[key])
    if event.get("type") == "guard":
        event["violations"] = [{"rule": v.get("rule"), "severity": v.get("severity")}
                               for v in event.get("violations") or []]
    return event


VERDICT_KEYS = ("ok", "type", "accused", "outcome", "ending", "attached", "rejected_attachments",
                "attempt", "final", "can_retry")


def verdict_for_the_game(verdict: dict) -> dict:
    """An accusation's answer as the game may see it: the outcome, never the judge's
    working (which pillars landed, what was held or said, contradictions). With it a
    player could tune a second accusation pillar by pillar. Same rule as bridge.accuse."""
    if not verdict.get("ok"):
        return {k: verdict[k] for k in ("ok", "why", "problem") if k in verdict}
    if verdict.get("judge_error") and verdict.get("judged_by") == "rules":
        return {"ok": False, "why": bridge.NOT_HEARD}      # not counted, so no reading of the rules' own score
    return {k: verdict[k] for k in VERDICT_KEYS if k in verdict}


def state_for_the_game(engine: Engine) -> dict:
    """The save-game data, without the QA log of what the guard stopped."""
    state = engine.state.to_dict()
    for one in state.get("suspects", {}).values():
        one.pop("guard_log", None)
    return state


_MAKE = threading.Lock()


def settings() -> Settings:
    global SETTINGS
    with _MAKE:
        if SETTINGS is None:
            SETTINGS = Settings()
        return SETTINGS


def hints() -> Hints:
    global HINTS
    with _MAKE:
        if HINTS is None:
            HINTS = Hints()
        return HINTS


def settings_door(path: str, q: dict, text: str) -> str:
    """The Settings screen's routes (settings.py says what the lines mean)."""
    st = settings()
    if path == "/bp/settings":
        return st.show()
    if path == "/bp/settings/apply":
        return st.apply_all()
    if path == "/bp/settings/step":
        if q.get("dir") not in ("-1", "1"):
            raise ValueError("dir must be -1 or 1")
        return st.step(q.get("key", ""), int(q["dir"]))
    if path == "/bp/settings/keep":
        return st.keep(q.get("yes") == "1")
    if path == "/bp/settings/reset":
        return st.reset(q.get("tab", ""))
    if path == "/bp/settings/bind":
        return st.bind(q.get("action", ""), text.strip())
    if path == "/bp/settings/screen":
        return st.screen(int(q.get("w", 0)), int(q.get("h", 0)))
    if path == "/bp/settings/bench":
        return st.benchmark(float(q.get("score", 0)))
    return bridge.line("error", "No such settings route.")


def game(name) -> Engine:
    """The night with this name, made on first use. The handler holds `engine.busy` around a turn, a link,
    a look and an accusation: each changes the same notebook, so they take turns."""
    if not isinstance(name, str) or not 0 < len(name) <= 64:
        raise ValueError("game must be a short name")
    with _MAKE:
        if name not in GAMES:
            while len(GAMES) >= MAX_GAMES:
                GAMES.pop(next(iter(GAMES)))
            GAMES[name] = Engine(PROVIDER)
            GAMES[name].grant(*[i for i in STUBS if i in case.ITEMS])
        return GAMES[name]


def body_size(headers) -> int:
    """The length the caller declared. Raises ValueError for one that is not a plain count, so a
    negative number can never make the server read until the caller hangs up."""
    size = int(headers.get("Content-Length") or 0)
    if size < 0:
        raise ValueError("Content-Length")
    return size


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"       # close after each reply: simple streaming

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def _trusted(self) -> bool:
        """Only the game on this PC may call. A browser page always sends Origin on a POST,
        and a page that reached us by a trick name sends that name as Host."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        from_browser = self.headers.get("Origin") or self.headers.get("Sec-Fetch-Site")
        if host in ("127.0.0.1", "localhost") and not from_browser:
            return True
        self._json({"error": "refused"}, 403)
        return False

    def _text(self, text: str, code=200):
        data = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def _bp(self, url, body: bytes):
        """The plain-text door for the Unreal game. See bridge.py."""
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        text = body.decode("utf-8", "replace")
        try:
            if url.path == "/bp/who":
                return self._text(PROVIDER_NAME)
            if url.path == "/bp/settings" or url.path.startswith("/bp/settings/"):
                if url.path in ("/bp/settings/step", "/bp/settings/keep", "/bp/settings/reset", "/bp/settings/bind",
                                "/bp/settings/screen", "/bp/settings/bench") and self.command != "POST":
                    return self._text("use POST", 405)
                return self._text(settings_door(url.path, q, text))
            if url.path == "/bp/ai":
                if not isinstance(PROVIDER, PlayerAI):
                    return self._text(bridge.line("ready", 1, "fixed", "fixed"))
                return self._text(bridge.ai_status(PROVIDER))
            if url.path == "/bp/key":
                if not isinstance(PROVIDER, PlayerAI):
                    return self._text(bridge.line("error", "Not available", "This server was started with a fixed provider."))
                return self._text(bridge.save_key(PROVIDER, q.get("service", ""), text.strip(), q.get("model")))
            if url.path in ("/bp/services", "/bp/test", "/bp/select", "/bp/forget"):      # docs/UI_SPEC.md
                if not isinstance(PROVIDER, PlayerAI):
                    return self._text(bridge.line("ready", 1, "fixed", "fixed"))
                if url.path == "/bp/services":
                    return self._text(bridge_ui.services(PROVIDER))
                if url.path == "/bp/test":
                    return self._text(bridge_ui.test_key(PROVIDER, q.get("service", ""), text.strip(), q.get("model")))
                if url.path == "/bp/select":
                    return self._text(bridge_ui.select(PROVIDER, q.get("service", ""), q.get("model")))
                return self._text(bridge_ui.forget(PROVIDER, q.get("service", "")))
            if url.path == "/bp/poll":
                return self._text(bridge.poll(q.get("turn", ""), int(q.get("from", 0))))
            engine = game(q.get("game", "default"))
            if url.path == "/bp/turn":      # answers at once with a turn id; the turn itself waits its turn (bridge.py)
                if q.get("suspect") not in case.SUSPECTS:
                    return self._text("unknown suspect", 400)
                present = [i for i in q.get("present", "").split(",") if i in case.ITEMS]
                return self._text(bridge.start_turn(engine, q["suspect"], text, present))
            # A change waits for the night's lock. A read waits only a moment: the notebook must still open
            # while a suspect is answering, and what it shows then is at worst one line behind.
            got = engine.busy.acquire(timeout=0.3 if url.path in BP_READS else -1)
            try:
                return self._bp_game(url, q, text, engine)
            finally:
                if got:
                    engine.busy.release()
        except (ValueError, KeyError, TypeError) as e:
            return self._text("bad request: the question could not be read by the suspects' helper", 400)
        except OSError:                     # Windows refused to read or write a key or a settings file
            return self._text(bridge.line("error", "Windows would not allow that", "Nothing was changed. Try again."))

    def _bp_game(self, url, q: dict, text: str, engine):
        """The routes that read or change one night's state; the caller holds that night's lock."""
        if url.path == "/bp/notebook":
            return self._text(bridge.notebook_text(engine))
        if url.path == "/bp/entries":
            return self._text(bridge_ui.entries(engine))
        if url.path == "/bp/shown":
            return self._text(bridge_ui.shown(engine, q.get("suspect", "")))
        if url.path == "/bp/case":
            return self._text(bridge_ui.case_status(engine))
        if url.path == "/bp/items":
            return self._text(bridge.items(engine))
        if url.path == "/bp/link":
            return self._text(bridge.link(engine, q.get("a", ""), q.get("b", "")))
        if url.path == "/bp/accuse":
            if q.get("accused") not in case.SUSPECTS:
                return self._text(bridge.line("refused", "name one of the three"))
            with ACCUSE_LOCK:
                return self._text(bridge.accuse(engine, q["accused"], text))
        if url.path == "/bp/hint":
            return self._text(hints().on(q.get("on", ""), len(engine.state.notebook), settings().values))
        if url.path == "/bp/observe":
            return self._text(bridge.observe(engine, q.get("item", "")))
        return self._text("not found", 404)

    def _ai(self, path: str, body: dict):
        if not isinstance(PROVIDER, PlayerAI):
            return self._json({"error": "this server was started with a fixed provider"}, 409)
        try:
            if path == "/ai":
                return self._json(PROVIDER.options())
            if path == "/ai/test":
                return self._json(PROVIDER.test(body.get("service"), body.get("key"), body.get("model")))
            if path == "/ai/save":
                return self._json(PROVIDER.save(body["service"], body.get("key", ""), body.get("model")))
            if path == "/ai/select":
                return self._json(PROVIDER.select(body["service"], body.get("model")))
            if path == "/ai/forget":
                return self._json(PROVIDER.forget(body["service"]))
        except (ValueError, KeyError) as e:
            return self._json({"error": str(e).strip("'\"")}, 400)
        except OSError:                     # the key vault refused; its own words stay out of the answer
            return self._json({"error": "Windows would not store or read the key"}, 500)
        return self._json({"error": "not found"}, 404)

    def do_GET(self):
        if not self._trusted():
            return
        url = urlparse(self.path)
        if url.path in BP_READS + ("/bp/poll", "/bp/services", "/bp/ai", "/bp/who", "/bp/settings", "/bp/settings/apply"):      # reads only; the rest need POST
            return self._bp(url, b"")
        if url.path.startswith("/bp/"):
            return self._text("use POST", 405)
        if url.path == "/ai":
            return self._ai("/ai", {})
        if url.path != "/state":
            return self._json({"error": "not found"}, 404)
        try:
            engine = game(parse_qs(url.query).get("game", ["default"])[0])
        except ValueError:
            return self._json({"error": "bad request"}, 400)
        got = engine.busy.acquire(timeout=0.3)
        try:
            self._json(state_for_the_game(engine))
        finally:
            if got:
                engine.busy.release()

    def do_POST(self):
        if not self._trusted():
            return
        try:
            size = body_size(self.headers)
            if size > MAX_BODY:
                return self._json({"error": "too large"}, 413)
            if self.path.startswith("/bp/"):
                return self._bp(urlparse(self.path), self.rfile.read(size))
            body = json.loads(self.rfile.read(size) or b"{}")
            if self.path.startswith("/ai/"):
                return self._ai(self.path, body)
            engine = game(body.get("game", "default"))
            if self.path == "/observe":
                with engine.busy:
                    return self._json(engine.observe(body["item"]))
            if self.path == "/link":
                with engine.busy:
                    return self._json(engine.link(body["a"], body["b"]))
            if self.path == "/accuse":
                with ACCUSE_LOCK, engine.busy:
                    return self._json(verdict_for_the_game(engine.accuse(body["accused"], str(body.get("text") or ""),
                                                                         body.get("attached") or [])))
            if self.path == "/give" and TEST_ROUTES:
                with engine.busy:
                    engine.grant(*[i for i in body["items"] if i in case.ITEMS])
                return self._json({"ok": True})
            if self.path != "/turn":
                return self._json({"error": "not found"}, 404)
            if body.get("suspect") not in case.SUSPECTS:
                return self._json({"error": "unknown suspect"}, 400)
            present = [i for i in (body.get("present") or []) if isinstance(i, str) and i in case.ITEMS]
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return self._json({"error": "bad request: " + fault_kind(f"{type(e).__name__}: {e}")}, 400)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.end_headers()
        with engine.busy:                   # one turn at a time in a night
            for event in engine.turn(body["suspect"], str(body.get("text", "")), present):
                self.wfile.write((json.dumps(for_the_game(event), ensure_ascii=False) + "\n").encode())
                self.wfile.flush()

    def log_message(self, *a):
        pass


def main():
    global PROVIDER, STUBS, PROVIDER_NAME, TEST_ROUTES
    ap = argparse.ArgumentParser(description="Nocturne suspect brain server (this PC only).")
    ap.add_argument("--provider", default="player",
                    help="player (the key from Settings, default), claude, openai, grok, local, online, mock")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--stub", default="", help="M4 only: comma-separated items each new game starts holding, e.g. T1,C07,C09")
    ap.add_argument("--test", action="store_true", help="answer /give, which puts items straight into a notebook (tests only)")
    args = ap.parse_args()
    TEST_ROUTES = args.test
    STUBS = [i.strip() for i in args.stub.split(",") if i.strip()]
    PROVIDER_NAME = args.provider
    if STUBS:
        print("*** STUB ITEMS ON (M4 only, must not ship): every game starts holding " + ", ".join(STUBS) + " ***", flush=True)
    PROVIDER = make(args.provider)
    print(f"Suspect brain on http://127.0.0.1:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
