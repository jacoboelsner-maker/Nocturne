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
