"""The local server the game talks to: the suspect brain's server, plus voice and face.

    python -m tools.suspect_voice.server                      the player's key, the on-device voice
    python -m tools.suspect_voice.server --provider mock --voice mock     no model, no voice files

It listens on this PC only and keeps the endpoints of tools/suspect_brain/server.py
(/observe, /link, /accuse, /give, /state, /ai...) with two changes: /turn is refused
here (a turn goes through /talk, so that only one runs in a game at a time), and
/state leaves out the QA log of stopped replies. It adds a way to hold an interview
that a Blueprint can use: Blueprints cannot read a reply while it is still arriving,
so the game starts a turn, then asks for what has happened since.

    POST /talk        {"game": "g1", "suspect": "lucia", "text": "...", "present": ["C09"]}
                      ("heard": the recogniser's note or its id, when the words were spoken: tools/suspect_brain/spoken.py)
                      -> {"turn": "ab12cd34", "next": 1, "done": false, "events": [beat]}
                      Answers as soon as the rules have chosen the reaction, before the model runs.
    GET  /talk/poll?turn=ab12cd34&since=1&wait=300
                      -> {"next": 3, "done": false, "events": [say, say]}
                      Waits up to `wait` ms for something new. Ask again until done is true.
    POST /talk/stream the same turn as one JSON event per line, for anything that can read a stream
    GET  /audio/<id>.wav          a clip named by a `say` event
    GET  /face?game=g1&suspect=lucia&ms=2000      the next stretch of idle face
                      add &body=1 for the body too in the same answer (one call, and the two stay in step),
                      and &attend=1 when the detective sits down with this suspect, &attend=0 on leaving
    GET  /body?game=g1&suspect=lucia&ms=2000      the next stretch of body alone (docs/ANIMATION.md)
    POST /say         {"game": "g1", "suspect": "lucia", "text": "Good evening, Detective.", "register": "calm"}
                      -> {"events": [say...]}   a written line, no model. The text is spoken as
                      given and is NOT checked by the guard: only for lines from data/story.
    GET  /voice       which voice is running, whether it is ready, and the curve names

The events are those of tools/suspect_brain (README, "Events the game receives") with
`say` in place of `speech`, and `face` and `body` added to `beat` and `tags`. docs/VOICE_PIPELINE.md
has every field.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import threading
import time
from http.server import ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ..suspect_brain import case_data as case, clock as night, server as brain
from ..suspect_brain.providers import make as make_provider
from . import tts, visemes
from .pipeline import CHANNELS, VoicePipeline

VOICE = None
AUDIO_DIR = None
PIPELINES: dict = {}
TURNS: dict = {}                    # turn id -> Turn
BUSY: dict = {}                     # game -> turn id still running
LOCK = threading.Lock()
KEEP_TURNS = 8
IDLE = None                         # the pipeline that draws idle faces before a night exists


def pipeline(name: str, make: bool = True) -> VoicePipeline:
    engine = brain.game(name, make)
    if name not in brain.GAMES:                 # only looking (an idle face) at a night that does not exist yet:
        global IDLE                             # no night is made, and one shared pipeline keeps the faces moving on
        with LOCK:
            if IDLE is None or IDLE.voice is not VOICE:
                IDLE = VoicePipeline(engine, VOICE, seed=0, audio_dir=AUDIO_DIR)
            return IDLE
    with LOCK:
        for old in [n for n in PIPELINES if n not in brain.GAMES]:      # its night was dropped: so is its voice
            del PIPELINES[old]
        if name not in PIPELINES or PIPELINES[name].engine is not engine:
            PIPELINES[name] = VoicePipeline(engine, VOICE, seed=len(PIPELINES), audio_dir=AUDIO_DIR)
        return PIPELINES[name]


for_the_game = brain.for_the_game       # words the guard stopped never leave the process (one rule, kept in the brain's server)


class Turn:
    """A turn under way: its events so far, for the game to collect."""

    def __init__(self, game: str, turn_id: str):
        self.game, self.id, self.events, self.done = game, turn_id, [], False
        self.changed = threading.Condition()

    def start(self, events) -> None:
        threading.Thread(target=self._run, args=(events,), daemon=True).start()

    def _run(self, events) -> None:
        try:
            for event in events:
                event = for_the_game(event)
                with self.changed:
                    self.events.append(event)
                    self.changed.notify_all()
        except Exception as e:                  # never leave the game asking for a turn that will not end
            with self.changed:
                self.events.append(for_the_game({"type": "done", "turn": self.id, "fault": f"{type(e).__name__}: {e}"}))
        finally:
            with self.changed:
                self.done = True
                self.changed.notify_all()
            with LOCK:
                if BUSY.get(self.game) is self:
                    del BUSY[self.game]

    def since(self, n: int, wait_ms: float) -> dict:
        deadline = time.monotonic() + max(0.0, min(wait_ms, 2000.0)) / 1000
        with self.changed:
            while len(self.events) <= n and not self.done:
                left = deadline - time.monotonic()
                if left <= 0:
                    break
                self.changed.wait(left)
            events = self.events[n:]
            return {"turn": self.id, "next": n + len(events), "events": events,
                    "done": self.done and n + len(events) >= len(self.events)}


MAX_SAY = 1000                      # /say speaks written lines; none is near this long


class Handler(brain.Handler):
    def _bytes(self, data: bytes, kind: str):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path.startswith("/audio/") or url.path in ("/talk/poll", "/face", "/body", "/voice"):
            if not self._trusted():
                return
            try:
                if url.path.startswith("/audio/"):
                    clip_id = os.path.basename(url.path)[:-4]
                    for p in list(PIPELINES.values()):
                        wav = p.audio.get(clip_id)
                        if wav:
                            return self._bytes(wav, "audio/wav")
                    return self._json({"error": "not found"}, 404)
                if url.path == "/talk/poll":
                    turn = TURNS.get(q.get("turn", ""))
                    if not turn:
                        return self._json({"error": "unknown turn"}, 404)
                    wait = float(q.get("wait", 250))
                    wait = min(10000.0, max(0.0, wait)) if wait == wait else 250.0      # a bounded wait; "nan" is no number
                    return self._json(turn.since(max(0, int(q.get("since", 0))), wait))
                if url.path in ("/face", "/body"):
                    if q.get("suspect") not in case.SUSPECTS:
                        return self._json({"error": "unknown suspect"}, 400)
                    seconds = max(0.2, min(10.0, float(q.get("ms", 2000)) / 1000))
                    attend = {"1": True, "0": False}.get(q.get("attend"))
                    p = pipeline(q.get("game", "default"), make=False)
                    if url.path == "/body":
                        return self._json(p.idle_body(q["suspect"], seconds, attend))
                    return self._json(p.idle(q["suspect"], seconds, body=q.get("body") == "1", attend=attend))
                return self._json(voice_status())
            except (ValueError, TypeError) as e:
                return self._json({"error": "bad request: " + brain.fault_kind(f"{type(e).__name__}: {e}")}, 400)
        if url.path == "/state":
            if not self._trusted():
                return
            try:
                engine = brain.game(q.get("game", "default"), make=False)
            except ValueError:
                return self._json({"error": "bad request"}, 400)
            try:
                return self._json(brain.read(engine, lambda: brain.state_for_the_game(engine)))
            except Exception:
                return self._json({"error": "the state could not be read"}, 500)
        return super().do_GET()

    def do_POST(self):
        if self.path == "/turn":
            if not self._trusted():
                return
            try:
                self.rfile.read(min(brain.body_size(self.headers), brain.MAX_BODY))
            except ValueError:
                pass
            return self._json({"error": "on this server a turn goes through /talk"}, 409)
        if self.path not in ("/talk", "/talk/stream", "/say"):
            return super().do_POST()
        if not self._trusted():
            return
        try:
            size = brain.body_size(self.headers)
            if size > brain.MAX_BODY:
                return self._json({"error": "too large"}, 413)
            body = json.loads(self.rfile.read(size) or b"{}")
            name, suspect = str(body.get("game", "default")), body.get("suspect")
            if suspect not in case.SUSPECTS:
                return self._json({"error": "unknown suspect"}, 400)
            text = str(body.get("text", ""))
            present = [i for i in (body.get("present") or []) if isinstance(i, str) and i in case.ITEMS]
            p = pipeline(name)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return self._json({"error": "bad request: " + brain.fault_kind(f"{type(e).__name__}: {e}")}, 400)
        if self.path == "/say":
            register = body.get("register") if body.get("register") in ("calm", "evasive", "caught", "cracking") else "calm"
            return self._json({"events": [for_the_game(e) for e in p.speak(suspect, text[:MAX_SAY], register)]})
        if self.path != "/say" and night.last_call(p.engine.state):
            return self._json({"error": brain.LAST_CALL}, 409)      # six o'clock: no more questions (clock.py)
        with LOCK:                              # one turn at a time in a game: a second would race the notebook
            if name in BUSY:
                return self._json({"error": "a turn is still running", "turn": BUSY[name].id}, 409)
            turn = Turn(name, secrets.token_hex(4))
            BUSY[name] = TURNS[turn.id] = turn
            for old in list(TURNS)[:-KEEP_TURNS]:
                if TURNS[old].done:
                    del TURNS[old]
        from tools.suspect_brain import spoken
        turn.start(p.turn(suspect, text, present, turn_id=turn.id, heard=spoken.take(body.get("heard"))))
        first = turn.since(0, 2000)             # the beat: rules only, a few milliseconds
        if self.path == "/talk":
            return self._json(first)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.end_headers()
        n = 0
        while True:
            got = turn.since(n, 2000)
            for event in got["events"]:
                self.wfile.write((json.dumps(event, ensure_ascii=False) + "\n").encode())
                self.wfile.flush()
            n = got["next"]
            if got["done"]:
                return


NO_VOICE = "The suspects have no spoken voices on this PC. Their words are shown as subtitles."
VOICE_DETAIL = ""                   # why the voice is not ready, for whoever reads the console; never sent to the game


def voice_status() -> dict:
    """Which voice runs and whether it can speak. A voice that is not installed, or whose files are missing,
    is not a fault: the game is told in a plain line, lines arrive without sound, and the settings are told,
    so subtitles stay on (tools/suspect_brain/settings.py). The reason, which may name a command or a file,
    goes to the console only."""
    global VOICE_DETAIL
    out = {"voice": VOICE.name, "ready": True, "problem": None, "fps": visemes.FPS,
           "letters": "A is 0.0, Y is 1.0; signed curves have M (0.5) as the middle",
           "channels": CHANNELS, "audio_dir": AUDIO_DIR}
    try:
        VOICE.warm()
    except Exception as e:                  # VoiceError, or a voice package that is half there and fails to load
        detail = str(e) if isinstance(e, tts.VoiceError) else f"{type(e).__name__}: {e}"
        if detail != VOICE_DETAIL:
            VOICE_DETAIL = detail
            print(f"[voice] no sound: {detail}", flush=True)
        out.update(ready=False, problem=NO_VOICE)
    try:
        brain.settings().set_voices(out["ready"])
    except Exception:
        pass                                # the settings file could not be read: the voice's state still stands
    return out


def main():
    global VOICE, AUDIO_DIR
    ap = argparse.ArgumentParser(description="Nocturne suspect brain, voice and face server (this PC only).")
    ap.add_argument("--provider", default="player", help="as tools.suspect_brain.server: player (default), claude, openai, grok, gemini, local, online, mock")
    ap.add_argument("--voice", default=None, help="kokoro (default, on this PC), gemini (the player's Google key), mock")
    ap.add_argument("--audio-dir", default=None, help="also write each clip here as a .wav file, for Unreal's media player")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--save", default="", help="keep the night in this file instead of the player's own folder")
    ap.add_argument("--no-save", action="store_true", help="keep nothing on disk (scripted runs: never write over a player's own night)")
    args = ap.parse_args()
    brain.PROVIDER = make_provider(args.provider)
    if not args.no_save:                        # the night is kept as the player goes (tools/suspect_brain/saves.py)
        brain.start_saving(args.save or None)
    brain.warm_up()                             # the free AI on this PC, if it is what will answer
    VOICE, AUDIO_DIR = tts.make(args.voice), args.audio_dir
    status = voice_status()                     # load the voice now, not on the first question
    print(f"Suspects on http://127.0.0.1:{args.port}  voice: {status['voice']}"
          + ("" if status["ready"] else f"  (NOT READY: {VOICE_DETAIL}; lines will be shown without sound)"))
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
