"""The saved night: one save, kept as the player goes, so a night can be left and come back to.

There are no slots and no Save button (docs/DECISIONS.md, D35). The helper already holds everything
that makes a night (state.py); this module writes it to one file after every thing the player does
that changes it, and reads it back when the title screen's "Continue the night" is pressed.

What is kept:

    the notebook           which lines, in the order they were written, who said each and their words
    connections            they are notebook lines too (kind: contradiction, deduction)
    each suspect           what they have admitted, what they have been shown, how pressed they are,
                           and every question and answer so far
    what has opened        the study's terrace doors, the ashtray
    accusations made       so the one retry is not handed out twice
    where the player is    position and facing, as the game last reported them
    the time of night      minutes since 23:10. The helper keeps the clock itself (clock.py); the
                           `clock=` the game still sends with its place is read and no longer used

What is not kept: the QA log of what the guard stopped (it holds raw model text), the mark that tells
real stage directions from typed ones (a new one is made each time a night is read back), and the
wording of notebook lines. Only a line's id, source and quote are written; title and text come from
the case data when the night is read back, so a corrected wording reaches a night saved before it, and
nothing typed into the file by hand can reach a suspect's prompt as if it were a clue. The questions
and answers themselves are read back as they were written, cleaned of control characters and of the
brackets stage directions use: a file edited by hand can change what a suspect is reminded they said,
as it can change anything else about that player's own night, but it cannot pose as the game.

A night that has ended (the case is closed) is not kept: its save is taken away, and the title offers
only a new night.

The file lives beside the player's settings (keystore.settings_dir(), %APPDATA%\\Nocturne on Windows):

    save.json            the night in progress
    save.previous.json   the night that was there before, when a different night wrote over it

Through the plain-text door (bridge.py):

    GET  /bp/save
         -> "save <0|1> <one line for the title screen>"
    POST /bp/save?game=<id>&x=&y=&z=&yaw=&clock=
         the game says where the player stands and what time it is (on the pause menu, every minute
         while walking, on leaving an interview). Only a night in which something has happened is kept.
         -> "saved <0|1>"
    POST /bp/continue?game=<id>
         the saved night becomes the night with this id
         -> "continue 1", then
            where  <x> <y> <z> <yaw>             only if the game ever reported it
            clock  <minutes since 23:10>
            reveal <id>                          one line for each thing that has opened
         or "continue 0 <why, for the title screen>"
"""
from __future__ import annotations

import json
import math
import re
import secrets
import threading
import time
from pathlib import Path

from . import accusation, case_data as case, clock as hours, keystore
from .prompt import clean_player_text
from .state import Entry, GameState, SuspectState

VERSION = 1
NIGHT_MINUTES = 420                     # 23:10 to the launch at 06:10 (CASE.md section 1)
SOURCES = set(case.SUSPECTS) | {"look", "link", "given"}
FLAGS = {r for s in case.SUSPECTS.values() for layer in s["layers"] for r in layer["reveals"]}
MAX_HISTORY = 400                       # turns kept for one suspect; far more than a night holds
MAX_TEXT = 6000                         # the longest reply or quote kept
MAX_BYTES = 4 * 1024 * 1024             # a save is some tens of kilobytes; anything past this is not ours
NOTHING = "Nothing is kept from an earlier night."
DAMAGED = "The night you left could not be read. Begin a new one."
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


# ----------------------------------------------------------------------------- what the game reports
def _number(value, lo: float, hi: float):
    try:
        v = float(value)
    except (TypeError, ValueError, OverflowError):      # a number too long to be one is not one
        return None
    return v if math.isfinite(v) and lo <= v <= hi else None


def place_from(q: dict) -> dict:
    """Where the player is and what time it is, from what the game sent. Anything that is not a sane
    number is left out, and a place needs all of x, y and z."""
    out: dict = {}
    xyz = [_number(q.get(k), -1e6, 1e6) for k in ("x", "y", "z")]
    if None not in xyz:
        out["x"], out["y"], out["z"] = xyz
        yaw = _number(q.get("yaw"), -720, 720)
        out["yaw"] = yaw if yaw is not None else 0.0
    clock = _number(q.get("clock"), 0, 100000)
    if clock is not None:
        out["clock"] = min(clock, float(NIGHT_MINUTES))
    return out


# ----------------------------------------------------------------------------- state <-> file
def pack(state: GameState) -> dict:
    """The night as it is written: ids and the player's own words, never the case's wording."""
    suspects = {}
    for name, st in state.suspects.items():
        suspects[name] = {"unlocked": list(st.unlocked), "shown": list(st.shown), "asked": list(st.asked), "pressure": st.pressure,
                          "history": [dict(h) for h in st.history], "deflect_i": st.deflect_i,
                          "nudged": dict(st.nudged)}
    return {"notebook": [{"id": e.id, "source": e.source, "quote": e.quote, "at": e.at}
                         for e in state.notebook.values()],
            "clock": state.clock, "heard": state.heard, "told": state.told, "room": state.room,
            "flags": list(state.flags), "suspects": suspects,
            "accusations": [dict(a) for a in state.accusations]}


def _strings(value, allowed, limit=200) -> list:
    """The strings of a list that are in `allowed`, once each, in order."""
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(v for v in value[:limit] if isinstance(v, str) and v in allowed))


def _text(value, limit=MAX_TEXT) -> str:
    """Words read back from the file: no control characters, and none of the brackets that mark a stage
    direction (prompt.clean_player_text does the same to what the player types)."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\x00-\x1f\x7f]+", " ", value[:limit]).replace("\u27e6", "(").replace("\u27e7", ")").strip()


def unpack(d) -> GameState:
    """A night read back. Raises ValueError for anything that is not a night; inside a night, whatever is
    unknown or out of range is dropped or brought into range, so a file from an older build, or one that
    was edited by hand, gives a playable night or none at all."""
    if not isinstance(d, dict) or not isinstance(d.get("suspects"), dict) or not isinstance(d.get("notebook"), list):
        raise ValueError("not a saved night")
    state = GameState()                     # with a new mark for stage directions: the old one is never written
    # The clock first, so no line can be stamped later than the night has got to. The chimes and captions
    # already passed are never played twice, and one not yet played is still owed.
    state.clock = hours.clamp(_number(d.get("clock"), 0, 1e6) or 0.0)
    state.heard = min(state.clock, hours.clamp(_number(d.get("heard"), 0, 1e6) or 0.0))
    state.told = min(state.clock, hours.clamp(_number(d.get("told"), 0, 1e6) or 0.0))
    state.room = d.get("room") if d.get("room") in hours.ROOM_NAMES else ""
    for row in d["notebook"][:len(case.ITEMS)]:
        if isinstance(row, dict) and row.get("id") in case.ITEMS and row["id"] not in state.notebook:
            item = case.ITEMS[row["id"]]
            source = row.get("source") if row.get("source") in SOURCES else "given"
            at = _number(row.get("at"), 0, state.clock)
            state.notebook[row["id"]] = Entry(row["id"], item["title"], item["text"], item["kind"], source,
                                              _text(row.get("quote")), at)
    state.flags = _strings(d.get("flags"), FLAGS)
    for name, sheet in case.SUSPECTS.items():
        one = d["suspects"].get(name)
        if not isinstance(one, dict):
            continue
        st = SuspectState()
        layers = [layer["id"] for layer in sheet["layers"]]
        st.unlocked = _strings(one.get("unlocked"), layers)
        st.shown = _strings(one.get("shown"), case.ITEMS)
        st.asked = _strings(one.get("asked"), case.ITEMS)
        pressure = _number(one.get("pressure"), -1e9, 1e9)
        st.pressure = max(0, min(100, int(pressure or 0)))
        deflect = _number(one.get("deflect_i"), 0, 1e9)
        st.deflect_i = int(deflect or 0)
        if isinstance(one.get("nudged"), dict):
            st.nudged = {k: int(v) for k, v in one["nudged"].items()
                         if k in case.ITEMS and isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 100}
        history = one.get("history") if isinstance(one.get("history"), list) else []
        for h in history[-MAX_HISTORY:]:
            if isinstance(h, dict):
                st.history.append({"detective": clean_player_text(_text(h.get("detective"))),
                                   "shown": _strings(h.get("shown"), case.ITEMS),
                                   "reply": _text(h.get("reply")), "beat": _text(h.get("beat"), 20),
                                   "safe_line": h.get("safe_line") is True})
        state.suspects[name] = st
    accusations = d.get("accusations") if isinstance(d.get("accusations"), list) else []
    for a in accusations[:20]:
        if (len(state.accusations) < 2 and isinstance(a, dict) and a.get("accused") in case.SUSPECTS
                and a.get("outcome") in accusation.OUTCOMES):
            pillars = a.get("pillars") if isinstance(a.get("pillars"), dict) else {}
            state.accusations.append({"accused": a["accused"], "outcome": a["outcome"],
                                      "pillars": {str(k)[:40]: v is True for k, v in list(pillars.items())[:10]},
                                      "text": _text(a.get("text")), "attached": _strings(a.get("attached"), case.ITEMS)})
    return state


def _count(n: int) -> str:
    words = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve")
    return (words[n] if n < len(words) else str(n)) + (" line" if n == 1 else " lines")


def title_line(lines: int, saved_at: float) -> str:
    """The small line beside "Continue the night". It never shows the game's clock (docs/UI_SPEC.md,
    rule 3: the player is never shown a clock); the day is the day the player stopped playing."""
    t = time.localtime(saved_at)
    return f"{_count(lines)} in the notebook. Left on {DAYS[t.tm_wday]} {t.tm_mday} {MONTHS[t.tm_mon - 1]}."


# ----------------------------------------------------------------------------- the file
class Saves:
    """The one saved night. Every method answers; none raises for a file that is missing, damaged or
    cannot be written: a night that cannot be kept must still be playable."""

    def __init__(self, path: Path | None = None, now=time.time):
        self.path = Path(path) if path else keystore.settings_dir() / "save.json"
        self.previous = self.path.with_name(self.path.stem + ".previous" + self.path.suffix)
        self.now = now
        self.lock = threading.Lock()        # the file and the two dicts below; never held while waiting for a night
        self.places: dict = {}              # game id -> where the player is and the time, as last reported
        self.nights: dict = {}              # game id -> the id of the night it is playing
        self.failed = ""                    # the kind of the last trouble writing, for the log ("" = none)

    # -- reading ----------------------------------------------------------
    def _read(self, path: Path | None = None):
        """The file as a dict, or None: no file, not ours, damaged, or written by a newer game."""
        try:
            raw = (path or self.path).read_bytes()
            if len(raw) > MAX_BYTES:
                return None
            d = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError, RecursionError):
            return None
        if not isinstance(d, dict) or d.get("game") != "nocturne" or d.get("version") != VERSION:
            return None
        return d

    def load(self):
        """(state, file) for the saved night, or (None, None)."""
        d = self._read()
        if d is None:
            return None, None
        try:
            inner = d.get("state")
            if isinstance(inner, dict) and "clock" not in inner:     # a night kept before the helper had a clock
                inner = {**inner, "clock": d.get("clock"), "heard": d.get("clock"), "told": d.get("clock")}
            return unpack(inner), d
        except Exception:                   # whatever is wrong with the file, it is "no night", not a crash
            return None, None

    def status(self) -> str:
        """For the title screen: is there a night to go back to, and one line about it."""
        from .bridge import line
        with self.lock:
            state, d = self.load()
        if state is None or state.case_closed:
            return line("save", 0, DAMAGED if self.path.exists() and state is None else NOTHING)
        saved_at = _number(d.get("saved_at"), 0, 1e11) or self.now()
        return line("save", 1, title_line(len(state.notebook), saved_at))

    # -- writing ----------------------------------------------------------
    def report(self, name: str, place: dict) -> None:
        """The game said where the player is. Remembered for the next write; nothing is written here."""
        if place:
            with self.lock:
                self.places[name] = {**self.places.get(name, {}), **place}
                self._trim()

    def _trim(self) -> None:
        for d in (self.places, self.nights):
            while len(d) > 32:
                d.pop(next(iter(d)))

    def keep(self, name: str, state: GameState) -> bool:
        """Write this night as the save. The caller holds the night's lock, so the state is whole.
        A night that has ended takes its own save away instead. True if the night is now on disk."""
        with self.lock:
            night = self.nights.setdefault(name, secrets.token_hex(8))
            self._trim()
            try:
                on_disk = self._read()
                if state.case_closed:
                    if on_disk is not None and on_disk.get("night") == night:
                        self.path.unlink()
                    return False
                place = dict(self.places.get(name, {}))
                place.pop("clock", None)                    # the game's own count; the night's clock is in the state
                data = {"game": "nocturne", "version": VERSION, "night": night, "saved_at": self.now(),
                        "place": place, "clock": state.clock, "state": pack(state)}
                text = json.dumps(data, ensure_ascii=False)
                self.path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.path.with_suffix(".tmp")
                tmp.write_text(text, encoding="utf-8")      # first: if this fails, what is on disk stays as it was
                if self.path.exists() and (on_disk is None or on_disk.get("night") != night):
                    self.path.replace(self.previous)        # another night, or a file we cannot read: set aside, not lost
                tmp.replace(self.path)
                self.failed = ""
                return True
            except (OSError, ValueError, TypeError) as e:   # cannot be kept: the night goes on
                self.failed = type(e).__name__
                return False

    # -- coming back ------------------------------------------------------
    def resume(self, name: str):
        """(state, lines) for "Continue the night": the saved night, now played under this game id, and
        what the game must do to stand where it was. (None, lines) if there is no night to go back to."""
        from .bridge import line
        with self.lock:
            state, d = self.load()
            if state is None or state.case_closed:
                return None, [line("continue", 0, DAMAGED if self.path.exists() and state is None else NOTHING)]
            night = d.get("night") if isinstance(d.get("night"), str) and d["night"] else secrets.token_hex(8)
            self.nights[name] = night[:64]
            place = place_from({**(d.get("place") if isinstance(d.get("place"), dict) else {}), "clock": state.clock})
            self.places[name] = dict(place)
            self._trim()
        out = [line("continue", 1)]
        if "x" in place:
            out.append(line("where", *(f"{place[k]:.1f}" for k in ("x", "y", "z", "yaw"))))
        out.append(line("clock", f"{place.get('clock', 0.0):.2f}"))
        out += [line("reveal", flag) for flag in state.flags]
        return state, out
