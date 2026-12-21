"""The detective's own voice: the microphone, what was said, and how it was said.

The player questions suspects aloud (the default) and may type instead. Everything here
runs on the player's PC and on the processor, never the graphics card. Guide: docs/SPEAKING.md.
"""
from __future__ import annotations

import threading

EAR = None
_MAKE = threading.Lock()


def ear(settings=None):
    """This PC's one ear. `settings` is the player's settings object (the brain's server passes its own)."""
    global EAR
    with _MAKE:
        if EAR is None:
            from .session import Ear
            if settings is None:
                from ..suspect_brain.settings import Settings
                settings = Settings()
            EAR = Ear(settings)
        return EAR


def take(heard_id) -> dict | None:
    """The `heard` record for a spoken question, by the id the game sent with it (`&heard=<id>`).
    None for anything unknown. Never raises: a question must never fail because of its tone."""
    try:
        return EAR.take(heard_id) if EAR is not None else None
    except Exception:
        return None


def can_speak(settings=None) -> bool:
    """Whether spoken questions can work on this PC, by a quick look that loads nothing and never raises.
    The Settings screen asks before any interview. With `settings` given, they are told the answer."""
    try:
        there = ear(settings).look()
    except Exception as e:                  # the ear itself could not be made: then questions are typed
        print(f"[ear] speaking is off: {type(e).__name__}", flush=True)
        there = False
        told = getattr(settings, "set_speaking", None)
        if told:
            told(False)
    return there
