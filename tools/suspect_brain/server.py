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

No reply ever contains a key. Requests that come from a web page are refused,
so a site open in the player's browser cannot reach this server.

How the shipped game hosts this (a bundled helper program, or the same logic
ported into the game) is open; the event format is the contract either way.
"""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import Engine, case_data as case
from .player_ai import PlayerAI
from .providers import make

GAMES: dict = {}
PROVIDER = None
MAX_BODY = 64 * 1024
ACCUSE_LOCK = threading.Lock()      # one accusation at a time: the retry limit must hold


def game(name: str) -> Engine:
    if name not in GAMES:
        GAMES[name] = Engine(PROVIDER)
    return GAMES[name]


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
        except OSError as e:                # the key vault refused
            return self._json({"error": str(e)}, 500)
        return self._json({"error": "not found"}, 404)

    def do_GET(self):
        if not self._trusted():
            return
        url = urlparse(self.path)
        if url.path == "/ai":
            return self._ai("/ai", {})
        if url.path != "/state":
            return self._json({"error": "not found"}, 404)
        self._json(game(parse_qs(url.query).get("game", ["default"])[0]).state.to_dict())

    def do_POST(self):
        if not self._trusted():
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                return self._json({"error": "too large"}, 413)
            body = json.loads(self.rfile.read(size) or b"{}")
            if self.path.startswith("/ai/"):
                return self._ai(self.path, body)
            engine = game(body.get("game", "default"))
            if self.path == "/observe":
                return self._json(engine.observe(body["item"]))
            if self.path == "/link":
                return self._json(engine.link(body["a"], body["b"]))
            if self.path == "/accuse":
                with ACCUSE_LOCK:
                    return self._json(engine.accuse(body["accused"], str(body.get("text") or ""),
                                                    body.get("attached") or []))
            if self.path == "/give":
                engine.grant(*[i for i in body["items"] if i in case.ITEMS])
                return self._json({"ok": True})
            if self.path != "/turn":
                return self._json({"error": "not found"}, 404)
            if body.get("suspect") not in case.SUSPECTS:
                return self._json({"error": "unknown suspect"}, 400)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return self._json({"error": f"bad request: {e}"}, 400)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.end_headers()
        for event in engine.turn(body["suspect"], str(body.get("text", "")), body.get("present", [])):
            event.pop("raw", None)
            self.wfile.write((json.dumps(event, ensure_ascii=False) + "\n").encode())
            self.wfile.flush()

    def log_message(self, *a):
        pass


def main():
    global PROVIDER
    ap = argparse.ArgumentParser(description="Nocturne suspect brain server (this PC only).")
    ap.add_argument("--provider", default="player",
                    help="player (the key from Settings, default), claude, openai, grok, local, online, mock")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    PROVIDER = make(args.provider)
    print(f"Suspect brain on http://127.0.0.1:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
