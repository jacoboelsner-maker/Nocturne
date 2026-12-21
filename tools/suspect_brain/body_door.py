"""The suspects' bodies, through the game's own door (docs/ANIMATION.md, D62).

The body engine is tools/suspect_voice/body.py. Until this file it reached the game only through
the voice server's /face?body=1, which the shipped game does not run: the game talks to this
helper's /bp door, and the suspects have no voice yet. So the three bodies also live here, one set
per night, told what each turn does as the turn happens:

    beat     the rules' first reaction: register, emotion, gesture and how hard it lands
    speech   a line of the answer: the suspect talks for as long as it takes to read, and the
             longer words are marked as the stressed ones (there is no lip sync to read them off)
    tags     the model's own register and emotion, and its gesture only if body.from_tags allows it

and the game asks for the next stretch whenever it likes:

    GET /bp/body?game=g1&suspect=lucia&ms=2000&attend=1
        -> body<t>fps<t>count<t>names, comma separated<t>letters (two a value, body.encode)
           or body<t>off<t>why, when the body engine cannot be loaded (the game then lets the rig breathe alone)

Every answer starts where the game is now, by the clock: before it makes the stretch the body is taken
back to the moment the game has reached (Body.rewind), so the game simply plays each answer from its
first frame the moment it arrives, and a beat that landed a moment ago is in the very next answer.
The game asks four times a second during an interview and about once a second otherwise.

Rules kept (tests/test_body_door.py):
    * the body is told exactly what the voice server would tell it, and nothing about who is lying;
    * the model's gesture reaches the body only through body.from_tags (no tells, no admissions);
    * a night whose game has never asked for a body gets none, a held night takes over the loose bodies the game
      was already playing, and a body never stops or slows a turn;
    * standard library only, and the voice package is loaded only when a body is first asked for.
"""
from __future__ import annotations

import re
import threading
import time

FIELD, ROW = "<t>", "<br>"
CHUNK_S = 2.0                   # how far ahead an answer reaches; the game asks again long before it ends
MAX_S = 4.0
READING_WPM = 160.0             # how long a line takes when it is only read (tools/suspect_voice/pipeline.py)
GAP_S = 0.25                    # between two lines of one answer
_WORD = re.compile(r"[A-Za-z\u00C0-\u024F']+")
_LOCK = threading.RLock()


def _engine():
    """tools/suspect_voice/body.py and face.flinch_for, or None if they cannot be loaded."""
    try:
        from ..suspect_voice import body as bodies
        from ..suspect_voice.face import flinch_for
        return bodies, flinch_for
    except Exception:                          # a broken voice package must never break the interview
        return None


def stresses(text: str) -> tuple[float, list]:
    """How long a line takes to say at reading pace, and where its stressed words fall (seconds from
    its start): the words of five letters or more, at most one each 0.35 s."""
    words = _WORD.findall(text or "")
    if not words:
        return 0.0, []
    per = 60.0 / READING_WPM
    out = []
    for i, w in enumerate(words):
        at = round(i * per + per * 0.3, 3)
        if len(w) >= 5 and (not out or at - out[-1] >= 0.35):
            out.append(at)
    return round(len(words) * per + 0.3, 3), out


class Bodies:
    """The three bodies of one night, and where the game has got to with each of them."""

    def __init__(self, seed: int = 0, clock=time.perf_counter):
        got = _engine()
        self.ok = got is not None
        self.clock = clock
        self.shown: dict = {}           # suspect -> (clock, the body's own time the game had reached then)
        self.talking: dict = {}         # suspect -> when its current line ends, on the body's own clock
        self.cue: dict = {}             # suspect -> the last beat, so tags that only repeat it change nothing
        if self.ok:
            self.mod, self.flinch_for = got
            self.bodies = {s: self.mod.Body(s, seed) for s in self.mod.POSTURE}
        else:
            self.bodies = {}

    def _reached(self, suspect: str) -> float:
        """Take the body back to the moment the game has reached, and return it."""
        body, now = self.bodies[suspect], self.clock()
        wall, reached = self.shown.get(suspect, (now, body.t))
        reached = min(body.t, reached + max(0.0, now - wall))
        body.rewind(reached)
        # rewind lands on a snapshot (one each tenth of a second), up to three frames short: play those frames
        # again and throw them away, so the next answer starts at the very frame the game had reached
        short = int(round((reached - body.t) * body.fps))
        if short > 0:
            body.chunk(short / body.fps)
        self.shown[suspect] = (now, body.t)
        return body.t

    def feed(self, suspect: str, event: dict) -> None:
        """One event of a turn, as the engine yields it. Never raises."""
        if not self.ok or suspect not in self.bodies or not isinstance(event, dict):
            return
        try:
            with _LOCK:
                self._feed(suspect, event)
        except Exception:
            pass

    def _feed(self, suspect: str, event: dict) -> None:
        kind, body = event.get("type"), self.bodies[suspect]
        if kind == "beat":
            self._reached(suspect)
            self.cue[suspect] = event
            body.react(register=event.get("register"), emotion=event.get("emotion"),
                       gesture=event.get("gesture"), flinch=self.flinch_for(event))
            # the first line waits for the written pause (the "wait" line the game is given)
            self.talking[suspect] = body.t + max(0, int(event.get("pause_ms") or 0)) / 1000.0
        elif kind == "speech":
            t = self._reached(suspect)
            seconds, accents = stresses(event.get("text", ""))
            if seconds <= 0:
                return
            start = max(t, self.talking.get(suspect, t))
            body.speaking(seconds, accents, at=start)
            self.talking[suspect] = start + seconds + GAP_S
        elif kind == "tags":
            cue = self.cue.get(suspect, {})
            if (event.get("emotion"), event.get("gesture")) == (cue.get("emotion"), cue.get("gesture")):
                return
            self._reached(suspect)
            gesture = event.get("gesture")
            ok = gesture != cue.get("gesture") and self.mod.from_tags(suspect, gesture)
            body.react(register=event.get("register"), emotion=event.get("emotion"), gesture=gesture if ok else None)

    def line(self, suspect: str, ms: float = CHUNK_S * 1000, attend: bool | None = None) -> str:
        """The next stretch of this suspect's body, from where the game is now, as one line."""
        if not self.ok:
            return FIELD.join(["body", "off", "the body engine is not in this helper"])
        if suspect not in self.bodies:
            return FIELD.join(["body", "off", "no such suspect"])
        seconds = max(0.2, min(MAX_S, (ms or CHUNK_S * 1000) / 1000.0))
        with _LOCK:
            body = self.bodies[suspect]
            self._reached(suspect)
            if attend is not None and (body.mode == "listening") != attend:
                body.attend(attend)
            track = body.chunk(seconds)
        return FIELD.join(["body", str(track.fps), str(len(track.channels)), ",".join(track.channels), self.mod.encode(track)])


def of(engine) -> Bodies:
    """The bodies of a night, made the first time they are needed."""
    with _LOCK:
        got = getattr(engine, "bodies", None)
        if not isinstance(got, Bodies):
            got = Bodies()
            try:
                engine.bodies = got
            except Exception:
                pass
        return got


def feed(engine, suspect: str, event: dict) -> None:
    """Called by bridge.start_turn for every event of a turn. Never raises, and never makes the bodies: a night
    whose game has not asked for a body yet has none to tell (and the turn is not slowed by loading the engine)."""
    try:
        got = getattr(engine, "bodies", None)
        if isinstance(got, Bodies):
            got.feed(suspect, event)
    except Exception:
        pass


_LOOSE: dict = {}                # game name -> Bodies, for a night the helper does not hold (the title screen)


def door(engine, q: dict) -> str:
    """GET /bp/body: the answer line (see the top of this file). `engine` None: the night is not held yet."""
    if engine is None:
        name = str(q.get("game", "default"))[:64]
        with _LOCK:
            if name not in _LOOSE:
                while len(_LOOSE) >= 8:
                    _LOOSE.pop(next(iter(_LOOSE)))
                _LOOSE[name] = Bodies()
            holder = _LOOSE[name]
    else:
        with _LOCK:
            holder = getattr(engine, "bodies", None)
            if not isinstance(holder, Bodies):
                # the night is held now: it takes over the bodies the game has been playing since the title screen,
                # so nothing snaps back to rest when the first answer begins
                name = str(q.get("game", "default"))[:64]
                holder = _LOOSE.pop(name, None) or Bodies()
                try:
                    engine.bodies = holder
                except Exception:
                    pass
    attend = {"1": True, "0": False}.get(q.get("attend", ""))
    try:
        ms = float(q.get("ms", CHUNK_S * 1000))
    except ValueError:
        ms = CHUNK_S * 1000
    if ms != ms:                                # NaN
        ms = CHUNK_S * 1000
    return holder.line(q.get("suspect", ""), ms, attend)
