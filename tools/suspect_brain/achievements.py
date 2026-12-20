"""Steam achievements: which ones a night has earned, and which of those the game has not been told yet.

Decision D36 (docs/release/ACHIEVEMENTS.md): achievements are outside the core loop, so nothing in the game
depends on this module, and the game plays the same without it. They only mark steps of the loop itself:
talk, gather, connect, reveal, accuse.

As with the settings and the teaching lines, the thinking is here and the Blueprint game stays simple.
Every rule reads the night's state and nothing else, so asking twice gives the same answer, and a night
that is loaded again earns nothing twice. The list the player sees (names, descriptions, icons) is
data/steam/achievements.json; a test keeps its `rule` names and the RULES below alike. That file does not
ship with the helper and is not needed by it.

The game asks through the plain-text door after anything that can change the night (a turn's end, a look,
a connection, an accusation), and once when it starts:

    POST /bp/achievements?game=<id>          what this night has newly earned
    POST /bp/achievements?game=<id>&all=1    everything ever earned on this PC, to hand to Steam again
                                             (for a player who was offline, or started without Steam)

and gets back nothing, or one line each, which it passes to Steam as they are:

    achievement <API_NAME>

What has been handed over is remembered in a small file beside the settings. A line counts as handed
over when the helper gives it, so the game must ask only when it can pass it on; `all=1` is the way back
if Steam was not there to take it. Steam itself ignores an achievement it already holds.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

from . import accusation, case_data as case, keystore
from .state import GameState

# Notebook lines that only stand in for another until the real one can be seen (case_data.OBSERVE).
_STAND_INS = {rule["otherwise"] for rule in case.OBSERVE.values() if "otherwise" in rule}
# A suspect's first story is written only while they still tell it (case_data: `when not L1`), and what joins
# to it goes with it. A night can pass them by for good, so no achievement may ask for them.
_FIRST_STORIES = {i for i, item in case.ITEMS.items() if item.get("kind") == "story"}
_MISSABLE = _FIRST_STORIES | {l["grants"] for l in case.LINKS if set(l["pair"]) & _FIRST_STORIES}
_ARREST = ("enough", "truth")


def _spoken(state: GameState) -> list:
    return [s for s, one in state.suspects.items() if one.history]


def _admitted(state: GameState) -> list:
    return [s for s, one in state.suspects.items() if one.unlocked]


def _from(state: GameState, source: str) -> bool:
    return any(e.source == source for e in state.notebook.values())


def _contradiction_shown(state: GameState) -> bool:
    return any(case.ITEMS.get(i, {}).get("kind") == "contradiction" and state.has(i)
               for one in state.suspects.values() for i in one.shown)


# rule name (data/steam/achievements.json) -> (api name, what it means in words, the test on the night's state)
RULES = {
    "first_question": ("ACH_FIRST_WORDS", "a first question has been put to anyone",
                       lambda st: bool(_spoken(st))),
    "first_look": ("ACH_FIRST_LOOK", "the notebook holds a line that came from looking at something",
                   lambda st: _from(st, "look")),
    "spoke_to_all": ("ACH_WHOLE_TABLE", "each of the three has been asked something",
                     lambda st: len(_spoken(st)) == len(st.suspects)),
    "first_connection": ("ACH_FIRST_LINK", "the notebook holds a line that came from a good connection",
                         lambda st: _from(st, "link")),
    "contradiction_shown": ("ACH_ON_THE_CONTRARY", "a contradiction from the notebook has been shown to a suspect",
                            _contradiction_shown),
    "first_admission": ("ACH_SMALL_CORRECTION", "anyone has given up one layer of their story",
                        lambda st: bool(_admitted(st))),
    "admission_from_all": ("ACH_EVERYONE", "each of the three has given up at least one layer",
                           lambda st: len(_admitted(st)) == len(st.suspects)),
    "study_open": ("ACH_LOCKED_ROOM", "the reveal that opens the closed room has happened",
                   lambda st: "STUDY_OPEN" in st.flags),
    "every_connection": ("ACH_LOOSE_ENDS", "every line a connection can write is in the notebook",
                         lambda st: all(st.has(l["grants"]) for l in case.LINKS if l["grants"] not in _MISSABLE)),
    "full_notebook": ("ACH_FULL_NOTEBOOK", "every line the case can write is in the notebook",
                      lambda st: all(st.has(i) for i in case.ITEMS if i not in _STAND_INS | _MISSABLE)),
    "accused": ("ACH_ACCUSED", "an accusation has been made and judged",
                lambda st: any(a.get("accused") for a in st.accusations)),      # silence at 06:00 names no one
    "right_person_held": ("ACH_RIGHT_NAME", "an accusation named the right person and ended in an arrest",
                          lambda st: any(a["accused"] == accusation.KILLER and a["outcome"] in _ARREST
                                         for a in st.accusations)),
    "the_truth": ("ACH_THE_TRUTH", "an accusation reached the best ending",
                  lambda st: any(a["outcome"] == "truth" for a in st.accusations)),
    "truth_first_time": ("ACH_ONE_BREATH", "the first accusation of the night reached the best ending",
                         lambda st: bool(st.accusations) and st.accusations[0]["outcome"] == "truth"),
}
ORDER = [api for api, _, _ in RULES.values()]


def earned(state: GameState) -> list[str]:
    """The api names this night has earned, in the list's order. Reads the state and changes nothing.
    The verdict of an accusation is already in the state (state.accusations) when engine.accuse returns."""
    return [api for api, _, test in RULES.values() if test(state)]


class Achievements:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else keystore.settings_dir() / "achievements_given.json"
        self.lock = threading.Lock()
        self.given: set[str] = set()
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(saved, list):
                self.given = {x for x in saved if x in ORDER}
        except (OSError, ValueError):
            pass                            # no file, or a damaged one: hand them over again; Steam ignores a repeat

    def on(self, state: GameState | None) -> str:
        """Lines for what this night has earned and the game has not been given yet, or ""."""
        from .bridge import line
        if state is None:
            return ""
        with self.lock:
            new = [api for api in earned(state) if api not in self.given]
            if new:
                self.given.update(new)
                try:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    tmp = self.path.with_suffix(".tmp")
                    tmp.write_text(json.dumps(sorted(self.given)), encoding="utf-8")
                    tmp.replace(self.path)
                except OSError:
                    pass                    # cannot be saved: still given only once this session
        return "\n".join(line("achievement", api) for api in new)

    def all(self) -> str:
        """Every achievement ever handed over on this PC, for the game to give Steam again."""
        from .bridge import line
        with self.lock:
            return "\n".join(line("achievement", api) for api in ORDER if api in self.given)
