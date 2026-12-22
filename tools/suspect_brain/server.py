"""A small local web server, so the Unreal game (or anything else) can use the
brain without knowing Python. It listens on this PC only.

    python -m tools.suspect_brain.server --provider local --port 8765

    POST /turn     {"game": "g1", "suspect": "lucia", "text": "...", "present": ["C09"]}
                   answers with one JSON event per line, as they happen
    POST /observe  {"game": "g1", "item": "C05"}
    POST /link     {"game": "g1", "a": "E1", "b": "C16"}
    POST /accuse   {"game": "g1", "accused": "enzo", "text": "...", "attached": ["C12"]}
    POST /bp/accuse?game=g1&accused=enzo&attached=C12,E1c     body: the player's words (bridge.py)
    POST /silence  {"game": "g1"}       06:00, and the player names no one: the night ends as "Not enough"
    POST /give     {"game": "g1", "items": ["T1"]}          (stubs for M4)
    GET  /state?game=g1                                      the night's data, for tools

The night is kept on disk as the player goes, and read back by "Continue the night" (saves.py):

    GET  /bp/save                                            is there a night to go back to
    POST /bp/save?game=g1&x=&y=&z=&yaw=&clock=                where the player stands, what time it is
    POST /bp/continue?game=g1                                the saved night becomes this night

The first five minutes (first_night.py, docs/FIRST_NIGHT.md):

    GET  /bp/prompts?pad=0|1                                 the labels under the aim dot, with the key or button
    POST /bp/nudge?game=g1&x=&y=                             nobody questioned yet: one of the three may speak up
    POST /bp/hint?game=g1&on=person|thing|entry&pad=0|1      a teaching line, the first time it is due (hints.py)

The clock of the night is the helper's (clock.py). The game says where the player stands and is told the time,
the room, and what the hour has brought:

    POST /bp/clock?game=g1&x=&y=&walking=1                    every two seconds while walking
                     fresh=1 on the first asking after the level loads: the hour's light and air are
                     sent whole (atmosphere.py), and after that only what has changed

How smoothly the game draws can be recorded (frames.py; off unless NOCTURNE_FRAME_LOG=1 or --frame-log):

    POST /bp/frames?n=&s=&worst=&slow=                        every second; answers "frames on" or "frames off"

With `--provider player` (the default) it also serves the first-launch key
prompt and the Settings screen (docs/AI_KEY_SETUP.md):

    GET  /ai                     services, models, costs, which has a key saved
    POST /ai/test    {"service": "grok", "key": "xai-...", "model": "best"}
                     tries a typed key without saving it; with no "key", tries the saved one
    POST /ai/save    {"service": "grok", "key": "xai-...", "model": "best"}
    POST /ai/select  {"service": "grok", "model": "fast"}    ("local" = the free AI on this PC)
    GET  /ai/local               the free AI on this PC (Ollama): {"using", "state", "model", "percent",
                     "download_gb", "vram_gb", "download_page"}; state is ready, loading, asleep, pulling,
                     no_model, off, not_installed, too_small or busy (player_ai.local_status).
                     Also GET /bp/local as one line:
                     "local <using 0|1> <state> <model> <percent> <download_gb> <download_page> <download stopped 0|1>"
    POST /ai/local/setup         the "Set up the free AI" button: starts Ollama, or the model's download,
                     or the load, whichever is next; answers like /ai/local. Also POST /bp/local/setup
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
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import Engine, atmosphere, body_door, bridge, bridge_ui, case_data as case, clock, spoken, vram
from .frames import FrameLog
from .settings import Settings
from .achievements import Achievements
from .hints import Hints
from . import first_night, keystore, script
from .saves import NOTHING as NOTHING_KEPT, Saves, place_from
from .player_ai import PlayerAI
from .providers import make

GAMES: dict = {}
PROVIDER = None
PROVIDER_NAME = ""
TEST_ROUTES = False                 # --test: /give is answered. For the automated tests; a released game never passes it.
STUBS: list = []                    # M4 only: items every new game starts with (--stub). Must not ship.
# The folder a player gets carries this file beside `tools` (tools/release/bundle_helper.py writes it into
# Helper\app). Where it is, nothing that hands out clues answers, whatever switch or variable says otherwise:
# /give is not a route, and --test and --stub are refused. So the test doors cannot ship by a slip in a
# start file, in the launcher, or by a player starting the helper by hand.
RELEASED_MARK = "RELEASED"
RELEASED = (Path(__file__).resolve().parents[2] / RELEASED_MARK).is_file()


def test_doors() -> bool:
    """Whether /give answers: only for the automated tests, and never in a released folder."""
    return TEST_ROUTES and not RELEASED


def stub_items() -> list:
    """What --stub hands every new night. Nothing in a released folder."""
    return [] if RELEASED else [i for i in STUBS if i in case.ITEMS]
ACHIEVEMENTS = None                 # which Steam achievements the game has been handed (achievements.py)
NUDGES = first_night.Nudges()         # who has already invited the detective over (first_night.py)
HINTS = None                        # which teaching lines this player has seen (hints.py); made on first use
SETTINGS = None                     # the player's settings (settings.py); made on first use
FRAMES = None                       # the frame record (frames.py); made on first use, off unless asked for
SCRIPT = False                      # a scripted night for testing the packaged game (script.py); False: not looked for yet
SAVES = None                        # the saved night (saves.py). None: nothing is kept; see start_saving
MAX_ATTACHED = 3                    # notebook lines laid beside an accusation through the game's door (the screen has three places)
MAX_BODY = 64 * 1024
MAX_GAMES = 8                       # the game plays one night at a time; past this the one used longest ago is dropped
BP_READS = ("/bp/notebook", "/bp/items", "/bp/entries", "/bp/shown", "/bp/case", "/bp/attachable")       # they show a night, and change nothing
BP_CHANGES = ("/bp/link", "/bp/accuse", "/bp/accuse/say", "/bp/observe", "/bp/silence")                                 # they wait for the night's lock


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
            SETTINGS.beside = beside_cmds
            SETTINGS.screen_hz = screen_hz
        return SETTINGS


_HZ: list = []


def screen_hz():
    """The main screen's refresh rate, asked of Windows once."""
    if not _HZ:
        from . import local_setup
        _HZ.append(local_setup.screen_hz())
    return _HZ[0]


def local_model():
    """The provider of the AI on this PC, if that is what answers, without making one; else None."""
    p = PROVIDER
    if isinstance(p, PlayerAI):
        return p._local_provider if p.using == "local" else None
    return p if hasattr(p, "choice") and hasattr(p, "_vram") else None


def beside_cmds() -> list:
    """Console commands that keep the game inside its share of the graphics card while the
    suspects' model is loaded on it (vram.py). None when a key answers, or the card has room."""
    p = local_model()
    on_the_card = getattr(p, "on_the_card", None)
    if p is None or on_the_card is None or not on_the_card():
        return []                           # nothing of ours is on the card: the game keeps all of it
    return vram.game_cmds(p._vram(), (p.choice or {}).get("vram_gb"))


def frames() -> FrameLog:
    global FRAMES
    with _MAKE:
        if FRAMES is None:
            FRAMES = FrameLog()
        return FRAMES


def frames_door(q: dict) -> str:
    """One second of play, as the game counted it (frames.py)."""
    log = frames()
    if log.on:
        p = local_model()
        answering = any(getattr(e, "turn_running", False) for e in list(GAMES.values()))
        log.add(q.get("n"), q.get("s"), q.get("worst"), q.get("slow"), answering,
                getattr(p, "model", "") if p is not None else getattr(PROVIDER, "using", "") or PROVIDER_NAME)
    return bridge.line("frames", "on" if log.on else "off")


def script_door(q: dict, saw: str) -> str:
    """The next thing a scripted night does (script.py). Tests only: a released game is told "off"."""
    global SCRIPT
    off = bridge.line("script", "off", "", "", "")
    if RELEASED:
        return off
    if q.get("ask") == "may":           # the game's -NocturneTour and -NocturneCase switches ask before doing anything
        return bridge.line("script", "may", "", "", "")
    with _MAKE:
        if SCRIPT is False:
            SCRIPT = script.from_surroundings(keystore.settings_dir() / "case_run.tsv")
    if SCRIPT is None:
        return off
    engine = game(q.get("game", "default"), make=False)
    return SCRIPT.next(saw, read(engine, lambda: list(engine.state.notebook)))


def caption_parts(text: str, most: int = 110) -> list:
    """A long spoken line as captions of whole sentences, none much over two lines on screen."""
    import re
    parts, now = [], ""
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        if now and len(now) + 1 + len(sentence) > most:
            parts.append(now)
            now = sentence
        else:
            now = (now + " " + sentence).strip()
    return parts + ([now] if now else [])


def opening() -> str:
    """Arturo's three lines at dinner, the only time he is heard (data/story/scenes.json, OPENING): one
    `say<t>Arturo Vale<t>text` row a line. With no voice on the PC the game shows them as captions."""
    from tools import story
    try:
        scene = next(s for s in story.load("scenes")["scenes"] if any(b.get("id") == "OPEN_030" for b in s.get("beats", [])))
        rows = [bridge.line("say", "Arturo Vale", part) for b in scene["beats"]
                if b.get("type") == "line" and b.get("speaker") == "arturo" for part in caption_parts(b["text"])]
    except (StopIteration, KeyError, OSError, ValueError):
        rows = []
    return bridge.ROW.join(rows) if rows else "none"


def hints() -> Hints:
    global HINTS
    with _MAKE:
        if HINTS is None:
            HINTS = Hints()
        return HINTS


def speaks() -> bool:
    """Does the player put questions aloud right now? Asked for a teaching line's wording when the game
    does not say. Never raises: with no recogniser or no microphone the answer is no."""
    try:
        from tools import suspect_ear
        return suspect_ear.ear(settings()).way() != "type"
    except Exception:
        return False


def start_saving(path=None) -> Saves:
    """From now on every night that changes is kept on disk. Each program that serves a real game calls
    this once as it starts (this server's main, the voice server's, the released game's launcher). It is
    not on by itself, so a test that only borrows the handler writes nothing to the player's folder."""
    global SAVES
    SAVES = Saves(path)
    return SAVES


def keep(name: str, engine: Engine) -> bool:
    """Write this night as the save. The caller holds the night's lock."""
    return SAVES is not None and SAVES.keep(name, engine.state)


def save_door(path: str, q: dict, verb: str) -> str:
    """The saved night's routes (saves.py says what the lines mean)."""
    if SAVES is None:
        if verb == "GET":
            return bridge.line("save", 0, NOTHING_KEPT)
        return bridge.line("saved", 0) if path == "/bp/save" else bridge.line("continue", 0, NOTHING_KEPT)
    if path == "/bp/save" and verb == "GET":
        return SAVES.status()
    name = q.get("game", "default")
    if path == "/bp/save":
        SAVES.report(name, place_from(q))
        engine = game(name, make=False)
        # Only a night in which something has happened is kept, and never half a turn: if a suspect is
        # answering, the place is remembered and written with the turn's own save when it ends.
        if name not in GAMES or not engine.busy.acquire(blocking=False):
            return bridge.line("saved", 0)
        try:
            return bridge.line("saved", 1 if keep(name, engine) else 0)
        finally:
            engine.busy.release()
    state, lines = SAVES.resume(name)
    if state is not None:
        engine = game(name)
        with engine.busy:
            engine.state = state
            atmosphere.forget(engine)       # the level is loaded afresh at 23:10's light: the hour is sent whole again
    return bridge.ROW.join(lines)


def achievements() -> Achievements:
    global ACHIEVEMENTS
    with _MAKE:
        if ACHIEVEMENTS is None:
            ACHIEVEMENTS = Achievements()
        return ACHIEVEMENTS


def clock_door(q: dict) -> str:
    """The clock's one route (clock.py says what the lines mean). Before anything has happened in a night
    there is no night to count in: the answer is the opening reading, 23:10, with the room the player is
    in, and walking about costs nothing yet. That keeps the rule that looking never makes a night."""
    name = q.get("game", "default")
    engine = game(name, make=False)
    if name not in GAMES:
        state = engine.state
        clock.walk(state, q.get("x"), q.get("y"))
        return bridge.line(*clock.reading(state))
    # A suspect is answering: the time as it stands, and nothing is counted or handed over until they finish.
    if not engine.busy.acquire(blocking=False):
        return bridge.line(*clock.reading(engine.state))
    try:
        state = engine.state
        before = (state.clock, state.heard, state.told, state.room)
        clock.walk(state, q.get("x"), q.get("y"))
        walking = q.get("walking", "1") != "0"
        lines = [bridge.line(*row) for row in clock.due(state, walking=walking)]
        # what the hour has done to the light and the air since this game last asked (atmosphere.py)
        lines += [bridge.line(*row) for row in atmosphere.memory(engine).due(state, walking, q.get("fresh") == "1")]
        if (state.clock, state.heard, state.told, state.room) != before:
            engine._changed()               # the night is kept with its new time (saves.py)
        return bridge.ROW.join([bridge.line(*clock.reading(state))] + lines)
    finally:
        engine.busy.release()


LAST_CALL = "lastcall"      # the answer to a question asked after 06:00: the game opens the accusation instead
SIX = "It is six o'clock. There is only the accusation now."
NOT_SIX = "It is not six o'clock yet. The night is still yours."


def too_early_for_silence(engine) -> bool:
    """Saying nothing ends the night only at the last call (D56): before 06:00 a stray request, or a key
    pressed by mistake, must not close a case the player is still working. The engine's own silence() is
    not tied to the hour; the tests and the story's scenes use it directly."""
    return not engine.state.case_closed and not clock.last_call(engine.state)


def speaking_known(st) -> None:
    """Before the Settings screen is drawn, or the saved settings are sent to the game: find out whether the
    player's spoken questions can be made out on this PC (tools/suspect_ear; a look at what is installed,
    nothing is loaded). Without the recogniser the Speaking tab says so and questions are typed. Whatever
    goes wrong here, the screen still opens."""
    try:
        from tools import suspect_ear
        suspect_ear.can_speak(st)
    except Exception as e:                  # the ear's code is not here at all
        print(f"[ear] speaking is off: {type(e).__name__}", flush=True)
        st.set_speaking(False)


def settings_door(path: str, q: dict, text: str) -> str:
    """The Settings screen's routes (settings.py says what the lines mean)."""
    st = settings()
    if path in ("/bp/settings", "/bp/settings/apply"):
        speaking_known(st)
    if path == "/bp/settings":
        return st.show()
    if path == "/bp/settings/apply":
        return st.apply_all()
    if path == "/bp/settings/step":
        if q.get("dir") not in ("-1", "1"):
            raise ValueError("dir must be -1 or 1")
        return st.step(q.get("key", ""), int(q["dir"]))
    if path == "/bp/settings/set":
        return st.choose(q.get("key", ""), q.get("value", ""))
    if path == "/bp/settings/keep":
        return st.keep(q.get("yes") == "1")
    if path == "/bp/settings/reset":
        return st.reset(q.get("tab", ""))
    if path == "/bp/settings/bind":
        return st.bind(q.get("action", ""), text.strip())
    if path == "/bp/settings/listen":
        return st.listen(q.get("action", ""))
    if path == "/bp/settings/screen":
        return st.screen(int(q.get("w", 0)), int(q.get("h", 0)))
    if path == "/bp/settings/bench":
        return st.benchmark(float(q.get("score", 0)))
    return bridge.line("error", "No such settings route.")


def game(name, make: bool = True) -> Engine:
    """The night with this name. The handler holds `engine.busy` around a turn, a link, a look and an
    accusation: each changes the same notebook, so they take turns (one lock a night, and no other lock
    that can wait is ever held with it, so there is no order to get wrong; the save's own short lock is
    only ever taken after it, saves.py).

    Only a change makes a night (`make`): a read of a night that does not exist is shown an empty one that
    is not kept, so nothing that merely looks can push a night out. When there are too many, the night
    used longest ago goes, and never one that is in the middle of a turn."""
    if not isinstance(name, str) or not 0 < len(name) <= 64:
        raise ValueError("game must be a short name")
    with _MAKE:
        if name in GAMES:
            GAMES[name] = GAMES.pop(name)               # used now: last in line to be dropped
            return GAMES[name]
        engine = Engine(PROVIDER)
        engine.grant(*stub_items())
        if not make:
            return engine
        engine.on_change = lambda: keep(name, engine)       # the night is kept as the player goes (saves.py)
        for old in list(GAMES):
            if len(GAMES) < MAX_GAMES:
                break
            if GAMES[old].busy.acquire(blocking=False):  # not mid-turn
                GAMES[old].busy.release()
                del GAMES[old]
        GAMES[name] = engine
        return engine


def read(engine, show):
    """What `show()` returns about a night, without waiting for a turn that is running: the notebook must
    open while a suspect answers. A turn can add a line while we look; then we simply look again."""
    for _ in range(20):
        try:
            return show()
        except RuntimeError:                # "dictionary changed size during iteration"
            time.sleep(0.01)
    with engine.busy:
        return show()


def body_size(headers) -> int:
    """The length the caller declared. Raises ValueError for one that is not a plain count, so a
    negative number can never make the server read until the caller hangs up."""
    size = int(headers.get("Content-Length") or 0)
    if size < 0:
        raise ValueError("Content-Length")
    return size


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"       # close after each reply: simple streaming
    timeout = 10                        # a caller that declares a body and never sends it does not hold a thread for good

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
                                "/bp/settings/screen", "/bp/settings/bench", "/bp/settings/set", "/bp/settings/listen") and self.command != "POST":
                    return self._text("use POST", 405)
                return self._text(settings_door(url.path, q, text))
            if url.path == "/bp/listen" or url.path.startswith("/bp/listen/"):      # the player's microphone (tools/suspect_ear)
                from tools import suspect_ear
                from tools.suspect_ear import door as ear_door
                return self._text(ear_door.door(suspect_ear.ear(settings()), url.path, q, self.command))
            if url.path in ("/bp/save", "/bp/continue"):
                return self._text(save_door(url.path, q, self.command))
            if url.path == "/bp/clock":
                return self._text(clock_door(q))
            if url.path == "/bp/frames":
                return self._text(frames_door(q))
            if url.path == "/bp/opening":       # Arturo's toast (D40): shown as captions as the night begins
                return self._text(opening())
            if url.path == "/bp/script":
                return self._text(script_door(q, text))
            if url.path == "/bp/ai":
                if not isinstance(PROVIDER, PlayerAI):
                    return self._text(bridge.line("ready", 1, "fixed", "fixed"))
                return self._text(bridge.ai_status(PROVIDER))
            if url.path in ("/bp/local", "/bp/local/setup"):
                if url.path == "/bp/local/setup" and self.command != "POST":
                    return self._text("use POST", 405)
                o = local_setup() if url.path == "/bp/local/setup" else local_status()
                return self._text(bridge.line("local", 1 if o["using"] else 0, o["state"], o["model"], o.get("percent", 0),
                                              o.get("download_gb", 0), o.get("download_page", ""),
                                              1 if o.get("download_failed") else 0))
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
            if url.path == "/bp/body":      # the next stretch of a suspect's body, from where the game is now (body_door.py)
                # a read: a night that does not exist yet is not made for it (body_door keeps a loose body set instead)
                return self._text(body_door.door(GAMES.get(q.get("game", "default")), q))
            if url.path in BP_READS:
                engine = game(q.get("game", "default"), make=False)
                return self._text(read(engine, lambda: self._bp_show(url, q, engine)))
            if url.path == "/bp/hint":      # looks at the notebook's length and answers at once, turn or no turn
                engine = game(q.get("game", "default"), make=False)
                # only lines that can be joined or put to someone: two dressing notes teach nothing (D56)
                usable = sum(1 for e in list(engine.state.notebook.values()) if e.kind != "note")
                return self._text(hints().on(q.get("on", ""), usable, settings().values,
                                             spoken=speaks() if "spoken" not in q else q["spoken"] == "1",
                                             pad=q.get("pad") == "1"))
            if url.path == "/bp/prompts":   # the labels under the aim dot (first_night.py): a read, turn or no turn
                return self._text(bridge.ROW.join(bridge.line(*row) for row in first_night.prompts(
                    settings().values, pad=q.get("pad") == "1")))
            if url.path == "/bp/nudge":     # nobody questioned yet: one of the three may speak up (first_night.py)
                if self.command != "POST":
                    return self._text("use POST", 405)
                name = q.get("game", "default")
                engine = game(name, make=False)
                try:
                    room = clock.room_at(float(q["x"]), float(q["y"]))
                except (KeyError, ValueError, OverflowError):
                    room = first_night.NUDGE_ROOM       # the game did not say where: as before, the parlor
                row = NUDGES.due(name, engine.state, clock.hhmm(engine.state.clock), room)
                return self._text(bridge.line(*row) if row else "")
            if url.path == "/bp/achievements":  # reads the night as it stands and answers at once, like a hint
                if q.get("all") == "1":
                    return self._text(achievements().all())
                engine = game(q.get("game", "default"), make=False)
                return self._text(read(engine, lambda: achievements().on(engine.state)))
            if url.path == "/bp/turn":
                if q.get("suspect") not in case.SUSPECTS:
                    return self._text("unknown suspect", 400)
                present = [i for i in q.get("present", "").split(",") if i in case.ITEMS]
                if clock.last_call(game(q.get("game", "default"), make=False).state):
                    return self._text(LAST_CALL, 409)       # six o'clock: no more questions (clock.py)
                turn_id = bridge.start_turn(game(q.get("game", "default")), q["suspect"], text, present,
                                            heard=spoken.take(q.get("heard")))
                return self._text(turn_id) if turn_id else self._text("a turn is still running", 409)
            if url.path in BP_CHANGES:
                engine = game(q.get("game", "default"))
                if "heard" in q:                    # before the night's lock: the recogniser has its own
                    q["heard"] = spoken.take(q["heard"])
                with engine.busy:
                    # six o'clock: only the accusation is left (clock.py). A look or a connection would be free
                    # and without end, since nothing can carry the clock further.
                    if url.path in ("/bp/observe", "/bp/link") and clock.last_call(engine.state):
                        return self._text("none" if url.path == "/bp/observe" else bridge.line("link", 0, SIX))
                    if url.path == "/bp/silence" and too_early_for_silence(engine):
                        return self._text(bridge.line("refused", NOT_SIX))
                    # A verdict the game never received (it hung up while the judge was slow) is not lost: the
                    # accusation was counted, so the next accusation request is answered with that verdict
                    # instead of being judged again or refused as "the case is closed".
                    accusing = url.path in ("/bp/accuse", "/bp/accuse/say")
                    answer = getattr(engine, "unsent_verdict", None) if accusing else None
                    if answer is None:
                        answer = self._bp_change(url, q, text, engine)
                    try:
                        self._text(answer)
                        if accusing:
                            engine.unsent_verdict = None
                    except OSError:
                        if accusing and answer.startswith("verdict"):
                            engine.unsent_verdict = answer
                    return None
            return self._text("not found", 404)
        except (ValueError, KeyError, TypeError) as e:
            return self._text("bad request: the question could not be read by the suspects' helper", 400)
        except OSError:                     # Windows refused to read or write a key or a settings file
            return self._text(bridge.line("error", "Windows would not allow that", "Nothing was changed. Try again."))

    def _bp_show(self, url, q: dict, engine) -> str:
        if url.path == "/bp/notebook":
            return bridge.notebook_text(engine)
        if url.path == "/bp/entries":
            return bridge_ui.entries(engine)
        if url.path == "/bp/shown":
            return bridge_ui.shown(engine, q.get("suspect", ""))
        if url.path == "/bp/case":
            return bridge_ui.case_status(engine)
        if url.path == "/bp/attachable":
            return bridge_ui.attachable(engine)
        return bridge.items(engine)

    def _bp_change(self, url, q: dict, text: str, engine) -> str:
        """The caller holds the night's lock."""
        if url.path == "/bp/link":
            return bridge.link(engine, q.get("a", ""), q.get("b", ""))
        if url.path == "/bp/accuse/say":
            return bridge.hear_accusation(engine, text, q.get("heard"), begin=q.get("open") == "1")
        if url.path == "/bp/accuse":
            if q.get("accused") not in case.SUSPECTS:
                return bridge.line("refused", "name one of the three")
            # &attached=C12,E1c: notebook lines laid beside the words (the judge drops any that are not held)
            attached = [i for i in q.get("attached", "").split(",") if i in case.ITEMS][:MAX_ATTACHED]
            return bridge.accuse(engine, q["accused"], text, attached)
        if url.path == "/bp/silence":
            return bridge.silence(engine)
        return bridge.observe(engine, q.get("item", ""))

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
            if path == "/ai/local/setup":
                return self._json(PROVIDER.local_setup())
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
        if url.path in BP_READS + ("/bp/poll", "/bp/body", "/bp/opening", "/bp/prompts", "/bp/services", "/bp/ai", "/bp/local", "/bp/who", "/bp/settings", "/bp/settings/apply", "/bp/save",
                        "/bp/listen", "/bp/listen/poll", "/bp/listen/check"):      # reads only; the rest need POST
            return self._bp(url, b"")
        if url.path.startswith("/bp/"):
            return self._text("use POST", 405)
        if url.path == "/ai":
            return self._ai("/ai", {})
        if url.path == "/ai/local":
            return self._json(local_status())
        if url.path != "/state":
            return self._json({"error": "not found"}, 404)
        try:
            engine = game(parse_qs(url.query).get("game", ["default"])[0], make=False)
        except ValueError:
            return self._json({"error": "bad request"}, 400)
        try:
            self._json(read(engine, lambda: state_for_the_game(engine)))
        except Exception:
            self._json({"error": "the state could not be read"}, 500)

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
            if self.path in ("/observe", "/link") and clock.last_call(engine.state):
                return self._json({"ok": False, "why": LAST_CALL})
            if self.path == "/observe":
                with engine.busy:
                    return self._json(engine.observe(body["item"]))
            if self.path == "/link":
                with engine.busy:
                    return self._json(engine.link(body["a"], body["b"]))
            if self.path == "/accuse":
                with engine.busy:
                    return self._json(verdict_for_the_game(engine.accuse(body["accused"], str(body.get("text") or ""),
                                                                         body.get("attached") or [])))
            if self.path == "/accuse/say":
                body["heard"] = spoken.take(body.get("heard"))
                with engine.busy:
                    r = engine.hear_accusation(str(body.get("text") or ""), body.get("heard"), body.get("attached") or [],
                                               begin=body.get("open") is True)
                    if r["step"] == "verdict":
                        seen = verdict_for_the_game(r)
                        return self._json({"step": "verdict" if seen.get("ok") else "refused", "say": "", **seen})
                    return self._json({k: r.get(k) for k in ("step", "say", "accused", "text", "why") if k in r})
            if self.path == "/silence":
                with engine.busy:
                    if too_early_for_silence(engine):
                        return self._json({"ok": False, "why": NOT_SIX})
                    return self._json(verdict_for_the_game(engine.silence()))
            if self.path == "/give" and test_doors():
                with engine.busy:
                    engine.grant(*[i for i in body.get("items", []) if i in case.ITEMS])
                    if body.get("clock"):           # tests and pictures only: the night moved to an hour, "03:00"
                        engine.state.clock = clock.minutes_at(str(body["clock"]))
                        clock.caught_up(engine.state)
                if body.get("gesture") and body.get("suspect") in case.SUSPECTS:
                    # tests and pictures only: a suspect's body plays one written gesture now (their tell, say)
                    body_door.of(engine).feed(body["suspect"], {"type": "beat", "gesture": str(body["gesture"])})
                return self._json({"ok": True})
            if self.path != "/turn":
                return self._json({"error": "not found"}, 404)
            if body.get("suspect") not in case.SUSPECTS:
                return self._json({"error": "unknown suspect"}, 400)
            present = [i for i in (body.get("present") or []) if isinstance(i, str) and i in case.ITEMS]
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            return self._json({"error": "bad request: " + fault_kind(f"{type(e).__name__}: {e}")}, 400)
        if clock.last_call(engine.state):
            return self._json({"error": LAST_CALL}, 409)    # six o'clock: no more questions (clock.py)
        heard = spoken.take(body.get("heard"))      # before the night's lock: the recogniser has its own
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.end_headers()
        with engine.busy:                   # one turn at a time in a night
            for event in engine.turn(body["suspect"], str(body.get("text", "")), present, heard=heard):
                self.wfile.write((json.dumps(for_the_game(event), ensure_ascii=False) + "\n").encode())
                self.wfile.flush()

    def log_message(self, *a):
        pass


def local_status() -> dict:
    """Whether the free AI on this PC is what answers, and whether it is loaded."""
    if isinstance(PROVIDER, PlayerAI):
        return PROVIDER.local_status()
    status = getattr(PROVIDER, "status", None)
    if status:
        return {"using": True, **status()}
    return {"using": False, "state": "off", "model": ""}


def local_setup() -> dict:
    """The "Set up the free AI" button. Only the player's own settings can be set up."""
    if isinstance(PROVIDER, PlayerAI):
        return PROVIDER.local_setup()
    return local_status()


def warm_up() -> None:
    """Start loading the AI on this PC now, if it is what will answer: the first load takes
    minutes and must not be the player's first question. Returns at once."""
    warm = getattr(PROVIDER, "warm", None)
    if warm:
        try:
            warm()
        except Exception:
            pass


def use_test_settings(test: bool, folder: str = "") -> str:
    """Where this helper keeps settings.json and the files beside it. A helper started for the automated
    tests (--test) must never write the player's own folder (%APPDATA%\\Nocturne): a scripted press on the
    Settings screen changed Jacob's real settings. `--settings <folder>` names one; with --test and none
    named (and NOCTURNE_SETTINGS_DIR not already set) a temporary folder is made. Returns the folder in
    use, or "" for the player's own. Saved AI keys are not files and are not moved by this."""
    import os
    import shutil
    import tempfile
    from . import keystore
    if folder:
        os.environ[keystore.SETTINGS_DIR_ENV] = folder
    elif test and not os.environ.get(keystore.SETTINGS_DIR_ENV, "").strip():
        own = keystore.settings_dir()
        made = tempfile.mkdtemp(prefix="nocturne-test-")
        # Which AI the player chose comes along as a copy, so a live test still talks to the service they
        # set up; whatever the test then changes stays in the copy.
        try:
            shutil.copyfile(own / "ai_settings.json", os.path.join(made, "ai_settings.json"))
        except OSError:
            pass                            # none chosen yet
        os.environ[keystore.SETTINGS_DIR_ENV] = made
    chosen = os.environ.get(keystore.SETTINGS_DIR_ENV, "").strip()
    if chosen:
        print(f"Settings are kept in {chosen} (not the player's own folder)", flush=True)
    return chosen


def keep_out_of_the_players_folder(released: bool, allowed: bool = False) -> str:
    """A helper run from the source tree (no RELEASED mark beside it) is somebody working on the game, not
    somebody playing it: play in the editor against a helper started by hand once wrote two test nights
    into the player's own save folder (2026-12-21). Such a helper keeps its settings and its saved night
    in a folder of its own unless `--players-folder` says otherwise. It steps aside when a folder is
    already named (NOCTURNE_SETTINGS_DIR, --settings, --test) or when APPDATA has been pointed elsewhere
    (the packaged test runs do that). Returns the folder now in use, or "" when nothing was changed."""
    import os
    import shutil
    import sys
    import tempfile
    from . import keystore
    if released or allowed or os.environ.get(keystore.SETTINGS_DIR_ENV, "").strip():
        return ""
    own = keystore.settings_dir()
    if sys.platform == "win32":
        players = Path.home() / "AppData" / "Roaming" / "Nocturne"
    else:
        players = Path.home() / ".config" / "nocturne"
    try:
        same = own.resolve() == players.resolve()
    except OSError:
        same = True
    if not same:
        return ""
    made = Path(tempfile.gettempdir()) / "nocturne-dev-settings"
    made.mkdir(parents=True, exist_ok=True)
    try:
        if not (made / "ai_settings.json").exists():
            shutil.copyfile(own / "ai_settings.json", made / "ai_settings.json")
    except OSError:
        pass                                # none chosen yet
    os.environ[keystore.SETTINGS_DIR_ENV] = str(made)
    print(f"This helper runs from the source tree: settings and the saved night are kept in {made}, "
          "not the player's own folder (--players-folder to use theirs)", flush=True)
    return str(made)


def main():
    global PROVIDER, STUBS, PROVIDER_NAME, TEST_ROUTES
    ap = argparse.ArgumentParser(description="Nocturne suspect brain server (this PC only).")
    ap.add_argument("--provider", default="player",
                    help="player (a saved key, else the free AI on this PC; default), claude, openai, grok, gemini, local, llamacpp, online, mock")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--stub", default="", help="M4 only: comma-separated items each new game starts holding, e.g. T1,C07,C09")
    ap.add_argument("--test", action="store_true", help="answer /give, which puts items straight into a notebook (tests only)")
    ap.add_argument("--save", default="", help="keep the night in this file instead of the player's own folder")
    ap.add_argument("--no-save", action="store_true", help="keep nothing on disk")
    ap.add_argument("--settings", default="", help="keep settings, hints and achievements in this folder instead of the player's own "
                                                   "(with --test and no folder named, a temporary one is made)")
    ap.add_argument("--players-folder", action="store_true",
                    help="from the source tree, keep settings and the night in the player's own folder (the default there is a folder of its own)")
    ap.add_argument("--frame-log", action="store_true", help="record how smoothly the game draws (frames.py); also NOCTURNE_FRAME_LOG=1")
    args = ap.parse_args()
    if RELEASED and (args.test or args.stub):
        print("This is the released game: --test and --stub do nothing here.", flush=True)
        args.test, args.stub = False, ""
    TEST_ROUTES = args.test
    use_test_settings(args.test, args.settings)
    keep_out_of_the_players_folder(RELEASED, args.players_folder)
    STUBS = [i.strip() for i in args.stub.split(",") if i.strip()]
    PROVIDER_NAME = args.provider
    if STUBS:
        print("*** STUB ITEMS ON (M4 only, must not ship): every game starts holding " + ", ".join(STUBS) + " ***", flush=True)
    PROVIDER = make(args.provider)
    if args.frame_log:
        frames().on = True
    if frames().on:
        print(f"Frames are recorded in {frames().path}", flush=True)
    # A brain started for the automated tests (--test) keeps nothing unless it is told where: the editor's
    # scripted play-throughs must always find a title screen with no night to continue.
    if args.save or not (args.test or args.no_save):
        print(f"The night is kept in {start_saving(args.save or None).path}", flush=True)
    warm_up()
    print(f"Suspect brain on http://127.0.0.1:{args.port}")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
