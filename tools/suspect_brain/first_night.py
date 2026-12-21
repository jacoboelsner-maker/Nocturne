"""The first five minutes: what a new player is shown between the title and the first question
(docs/FIRST_NIGHT.md).

STYLE.md section 9 allows three one-line teaching prompts and no objective markers, and none is added
here. A player who has never played is carried by three things that are not tutorials:

- the label under the aim dot, which names what the key in front of it would do right now
  ("E   Speak with Lucia Vale"). It is there every time, for every player, and says nothing that the
  room does not;
- the three teaching lines (hints.py), now shown with the button of whatever the player is holding,
  keyboard or gamepad;
- the people in the room. If nobody has been spoken to after a while, one of the three says a written
  line that invites the question (data/story/ambient.json, moment "wait"). At most one each, in the
  order Lucia, Nico, Enzo, only while the detective is in the parlor with them, and never again once
  anyone has been questioned or an interview has been opened.

The game is Blueprints only (D8), so the choosing is here and the game shows what it is sent:

    GET  /bp/prompts?pad=0|1                 every label the walking view can show, asked once at Begin
                                              and again when the player changes between keys and gamepad
        prompt <target> <key to show, may be empty> <words>
    POST /bp/nudge?game=<id>&x=&y=            asked after every NUDGE_EVERY seconds of walking; x, y: where
                                              the player stands (nobody speaks up unless that is the parlor)
        say <suspect> <line id> <NAME as subtitles show it> <words> <emotion> <gesture> <seconds>
    POST /bp/hint?...&pad=1                   the teaching line with the gamepad's button in front

A target is a suspect's id, or an examinable thing's id (and its first three characters, which is the
tag tools/unreal/place_evidence.py gives the actor).
"""
from __future__ import annotations

import threading

from . import settings as SET

# What the gamepad's buttons do (D9: Interact is A). They are fixed, so they are named here and not in
# the player's settings: `words` is what the screen shows, `key` is Unreal's name for the button, which
# tools/unreal/first_night/bp_detective_walk.dsl listens for.
PAD = {
    "interact": ("A", "Gamepad_FaceButton_Bottom"),
    "notebook": ("Y", "Gamepad_FaceButton_Top"),
    "pause": ("Menu", "Gamepad_Special_Right"),
}
# Key names that read badly in front of a line, by SET.fold, so the engine's inner name ("SpaceBar") and its
# shown name ("Space Bar") read the same. Anything else is shown as it is ("E", "Tab", "F").
SHORT = {SET.fold(k): v for k, v in {
    "SpaceBar": "Space", "Escape": "Esc", "LeftMouseButton": "Mouse", "RightMouseButton": "Right mouse",
    "LeftShift": "Shift", "RightShift": "Right shift", "LeftControl": "Ctrl", "RightControl": "Right ctrl",
    "LeftAlt": "Alt", "RightAlt": "Right alt", "BackSpace": "Backspace", "CapsLock": "Caps lock"}.items()}
DEFAULT_KEYS = {"key_" + action: key for action, _, key in SET.ACTIONS}
DEFAULT_KEYS.update({"key_" + action: key for action, key in SET.FIXED.items()})

VERB = {"document": "prompt.read", "worn": "prompt.look", "object": "prompt.examine"}   # by the thing's kind (evidence.json)

NUDGE_EVERY = 45        # seconds of walking between askings, counted by the game in looks of LOOK_EVERY
LOOK_EVERY = 0.2        # seconds between the game's looks at what is in front
NUDGE_ROOM = "parlor"   # where the three wait (OPEN_370); nobody calls across the house
NUDGE_ORDER = ("lucia", "nico", "enzo")
NUDGE_SECONDS = 6       # how long the line stays, with no voice to time it by


def key_words(action: str, values: dict | None = None, pad: bool = False) -> str:
    """What to show in front of a line for this action: the gamepad's button, or the player's own key."""
    if pad:
        return PAD.get(action, ("", ""))[0]
    key = (values or {}).get("key_" + action) or DEFAULT_KEYS.get("key_" + action, "")
    return SHORT.get(SET.fold(key), key)


def prompts(values: dict | None = None, pad: bool = False) -> list[tuple]:
    """Every label the walking view can show now: [("prompt", target, key, words)]. A label names the
    act and never the thing, so nothing unexamined is described ("Read", not "Read the letter")."""
    from tools import story
    words = story.load("ui_text")["strings"]
    key = key_words("interact", values, pad)
    rows = [("prompt", who, key, words["prompt.speak"].format(name=words["name." + who])) for who in story.SUSPECTS]
    items = story.evidence()
    seen = set()
    # Whole ids first, so "C12" is the burnt page's own row and not the first three letters of "C12_ASH".
    for target, item in [(i["id"], i) for i in items] + [(i["id"][:3], i) for i in items]:
        if target not in seen:
            seen.add(target)
            rows.append(("prompt", target, key, words[VERB[item["kind"]]]))
    return rows


class Nudges:
    """Who has already invited the detective over, night by night (the game gives every level load a
    new night id). Kept in memory only, so a continued night in which nobody was ever questioned may be
    invited once more."""

    def __init__(self):
        self.lock = threading.Lock()
        self.said: dict[str, list[str]] = {}

    def due(self, game: str, state, clock: str = "23:10", room: str = NUDGE_ROOM) -> tuple | None:
        """The line to show now, or None. Nothing once anyone has been questioned, the case is closed,
        each of the three has spoken once, or the detective is not in the room they are in."""
        from tools import story
        if room != NUDGE_ROOM or state.case_closed or any(s.history for s in state.suspects.values()):
            return None
        tokens = story.tokens_from_state(state)
        names = story.load("ui_text")["subtitles"]["speakers"]
        with self.lock:
            said = self.said.setdefault(game, [])
            for who in NUDGE_ORDER:
                if who in said:
                    continue
                l = story.ambient(who, "wait", tokens, clock)
                if l is None:
                    continue
                said.append(who)
                return ("say", who, l["id"], names[who], l["text"], l["emotion"], l["gesture"], NUDGE_SECONDS)
        return None

    def forget(self, game: str) -> None:
        with self.lock:
            self.said.pop(game, None)
