"""Game state for the conversation loop: the notebook, and per suspect what has
been admitted, what they have been shown, how pressed they are, and the
transcript. Plain data, JSON round-trip, so the game can save and load it."""
from __future__ import annotations

import copy
import secrets
from dataclasses import dataclass, field, asdict

from . import case_data as case


@dataclass
class Entry:
    """One notebook line. `text` is the written, canonical wording; `quote` is
    what the suspect actually said when it came from an interview."""
    id: str
    title: str
    text: str
    kind: str
    source: str            # "lucia" / "nico" / "enzo" / "look" / "link" / "given"
    quote: str = ""
    at: float | None = None       # the time of night it was written, minutes since 23:10 (clock.py)


@dataclass
class SuspectState:
    unlocked: list = field(default_factory=list)   # layer ids, in the order they cracked
    shown: list = field(default_factory=list)      # notebook ids put in front of this suspect
    asked: list = field(default_factory=list)      # ids named in a question to them (ITEMS[..]["asked"], D42)
    pressure: int = 0                              # 0..100, drives composure and tells only
    history: list = field(default_factory=list)    # [{"detective", "shown", "reply"}]
    guard_log: list = field(default_factory=list)  # what the guard stopped, for QA
    deflect_i: int = 0
    # How many times each thing this suspect volunteers has been cued and not said.
    # Pressed after one miss; on the third turn the engine says the written line itself (see Engine.turn).
    nudged: dict = field(default_factory=dict)
    # Spoken play (spoken.py): which "say that again" line is next, and how many silences in a
    # row the suspect has already remarked on.
    again_i: int = 0
    quiet_n: int = 0

    @property
    def composure(self) -> str:
        return "calm" if self.pressure < 30 else "guarded" if self.pressure < 60 else "shaken"


@dataclass
class GameState:
    notebook: dict = field(default_factory=dict)   # id -> Entry
    flags: list = field(default_factory=list)      # "STUDY_OPEN", "ASHTRAY"
    suspects: dict = field(default_factory=lambda: {s: SuspectState() for s in case.SUSPECTS})
    # Marks real stage directions; the player cannot know or type it.
    token: str = field(default_factory=lambda: secrets.token_hex(4))
    accusations: list = field(default_factory=list)   # one record per accusation made, in order
    # The clock of the night (clock.py). Minutes since 23:10; only what the detective does moves it.
    clock: float = 0.0
    heard: float = 0.0      # the clock's chimes have been played up to here
    told: float = 0.0       # the hour captions have been shown up to here
    room: str = ""          # where the player last stood, by the level's floor plan

    # -- notebook ---------------------------------------------------------
    def has(self, item_id: str) -> bool:
        return item_id in self.notebook

    def add(self, item_id: str, source: str, quote: str = "") -> Entry | None:
        """Add an item to the notebook. Returns the entry if it is new."""
        if item_id in self.notebook:
            return None
        item = case.ITEMS[item_id]
        entry = Entry(item_id, item["title"], item["text"], item["kind"], source, quote, self.clock)
        self.notebook[item_id] = entry
        return entry

    # -- conditions -------------------------------------------------------
    def token_true(self, tok: str, suspect: str, showing=()) -> bool:
        """`L1` = this suspect's layer is unlocked; `shown:C06`; `flag:X`; `has:C05`."""
        if tok.startswith("shown:"):
            return tok[6:] in self.suspects[suspect].shown or tok[6:] in showing
        if tok.startswith("flag:"):
            return tok[5:] in self.flags
        if tok.startswith("has:"):
            return self.has(tok[4:])
        return tok in self.suspects[suspect].unlocked

    def when(self, cond: dict | None, suspect: str, showing=()) -> bool:
        """`showing`: what is put in front of the suspect this very turn."""
        if not cond:
            return True
        t = lambda k: self.token_true(k, suspect, showing)
        return (all(t(k) for k in cond.get("all", []))
                and (not cond.get("any") or any(t(k) for k in cond["any"]))
                and not any(t(k) for k in cond.get("not", [])))

    # -- accusation ------------------------------------------------------
    @property
    def case_closed(self) -> bool:
        """One accusation, and one retry only after a "not enough" (CASE.md section 8)."""
        a = self.accusations
        return bool(a) and (len(a) >= 2 or a[0]["outcome"] != "not_enough")

    # -- save / load ------------------------------------------------------
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "GameState":
        d = copy.deepcopy(d)        # the loaded game must not share lists with the data it came from
        gs = cls(flags=list(d["flags"]), token=d["token"], accusations=list(d.get("accusations", [])),
                 clock=d.get("clock", 0.0), heard=d.get("heard", 0.0), told=d.get("told", 0.0), room=d.get("room", ""))
        gs.notebook = {k: Entry(**v) for k, v in d["notebook"].items()}
        gs.suspects = {k: SuspectState(**v) for k, v in d["suspects"].items()}
        return gs
