"""Voices. A voice is anything with

    say(text, suspect, register) -> Clip      one sentence, or part of one
    warm()                                    load whatever is slow to load
    name

Which one runs is a setting, like the suspects' AI:

    kokoro   on the player's PC, free, no key (the default; DECISIONS D21)
    gemini   online, on the player's own Google key (optional; proposal P6)
    mock     a hum with the right timing, for tests and machines with no voice model
"""
from __future__ import annotations

import os

from .base import Clip, VoiceError

__all__ = ["make", "Clip", "VoiceError"]


def make(name: str | None = None, **kw):
    name = name or os.environ.get("NOCTURNE_VOICE", "kokoro")
    if name == "kokoro":
        from .kokoro import KokoroVoice
        return KokoroVoice(**kw)
    if name == "gemini":
        from .gemini import GeminiVoice
        return GeminiVoice(**kw)
    if name == "mock":
        from .mock import MockVoice
        return MockVoice(**kw)
    raise ValueError(f"unknown voice {name!r}: use kokoro, gemini or mock")
