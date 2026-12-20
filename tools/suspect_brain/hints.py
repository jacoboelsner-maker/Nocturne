"""The three teaching lines, each shown once, at the moment it is useful.

STYLE.md section 9 allows "no tutorials beyond three one-line prompts". Those three are written in the
opening (data/story/scenes.json, the beats of type "prompt"), and each carries `when`: the moment it is
held for. Nothing is added to them here: this module only decides when a line is due, puts the player's
own key in front of it (settings.py, so a changed key is never taught wrongly), and remembers that it
has been shown. The memory is a small file beside the settings, so a player is taught once on this PC,
not once a night. A line counts as shown when the helper hands it over, so the game must ask only when it
can show it (while walking, not under a menu).

The game tells the helper what just happened, through the plain-text door:

    POST /bp/hint?game=<id>&on=person      someone is close enough to speak to
    POST /bp/hint?game=<id>&on=thing       something that can be examined is within reach
    POST /bp/hint?game=<id>&on=entry       the notebook has a new line
         (&spoken=1 when the player speaks to the suspects: the line's spoken wording, where it has one)
         (&pad=1 when the player is holding a gamepad: its button is shown in place of the key)

and gets back either nothing, or one line to show:

    hint <beat id> <key name, may be empty> <the words> <seconds to show it>
"""
from __future__ import annotations

import json
import threading
from pathlib import Path

from . import keystore

SECONDS = 8
# What the game can report -> the `when` a prompt may be held for (scenes.json), and what that means in words.
MOMENTS = {
    "person": ("near_person", "the first time someone is close enough to speak to"),
    "thing": ("near_thing", "the first time something that can be examined is within reach"),
    "entry": ("two_entries", "the first time the notebook holds two lines"),
}
WHEN = {when: words for when, words in MOMENTS.values()}


def prompts() -> list[dict]:
    from tools import story
    return story.hints()


class Hints:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else keystore.settings_dir() / "hints_shown.json"
        self.lock = threading.Lock()
        self.shown: set[str] = set()
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(saved, list):
                self.shown = {x for x in saved if isinstance(x, str)}
        except (OSError, ValueError):
            pass                            # no file, or a damaged one: teach again rather than never

    def on(self, event: str, entries: int = 0, keys: dict | None = None, spoken: bool = False, pad: bool = False) -> str:
        """The line that is due now, or "". `entries` is how many lines the notebook holds; `keys` is the
        player's settings (key_<action> -> key name). `spoken`: the player talks to the suspects through a
        headset, so a line that has a spoken wording (`text_spoken` in scenes.json) is shown in that.
        `pad`: the player is holding a gamepad, so its button is shown in place of the key (first_night.py)."""
        from .bridge import line
        when = MOMENTS.get(event, ("",))[0]
        if not when or (when == "two_entries" and entries < 2):
            return ""
        try:
            lines = prompts()
        except (ImportError, OSError, ValueError, KeyError):
            return ""                       # the story file is missing or damaged: no teaching line, the game goes on
        with self.lock:
            for p in lines:
                if p["when"] == when and p["id"] not in self.shown:
                    self.shown.add(p["id"])
                    try:
                        self.path.parent.mkdir(parents=True, exist_ok=True)
                        tmp = self.path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(sorted(self.shown)), encoding="utf-8")
                        tmp.replace(self.path)
                    except OSError:
                        pass                # cannot be saved: still shown only once this session
                    from .first_night import key_words      # the same name the label under the aim dot shows
                    key = key_words(p["key"], keys, pad) if p.get("key") else ""
                    return line("hint", p["id"], key, (spoken and p.get("text_spoken")) or p["text"], SECONDS)
        return ""
