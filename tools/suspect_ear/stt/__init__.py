"""Speech recognisers. `make()` gives the one for this PC; `make("mock")` a stand-in for tests."""
from __future__ import annotations

from .base import EarError, Heard, Recogniser


def make(name: str | None = None) -> Recogniser:
    name = (name or "whisper").lower()
    if name == "mock":
        from .mock import MockRecogniser
        return MockRecogniser()
    if name == "whisper" or name.startswith("whisper-"):
        from .whisper import WhisperRecogniser
        return WhisperRecogniser(name[8:] or None)
    raise ValueError(f"unknown recogniser {name!r}: use whisper, whisper-tiny.en, whisper-base.en, whisper-small.en or mock")
