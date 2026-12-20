"""What every speech recogniser gives the ear."""
from __future__ import annotations

from dataclasses import dataclass


class EarError(Exception):
    """The recogniser cannot work. `setup` means: not until the player (or the installer) changes something."""

    def __init__(self, message: str, setup: bool = False):
        super().__init__(message)
        self.setup = setup


@dataclass
class Heard:
    text: str
    ms: float = 0.0             # how long working the words out took


class Recogniser:
    name = "none"

    def warm(self) -> None:
        """Load now, so the first question does not wait. Raises EarError if it cannot work."""

    def present(self) -> bool:
        """A quick look, with nothing loaded: is everything this recogniser needs on this PC?"""
        return True

    def hear(self, pcm: bytes) -> Heard:
        """The words in 16 kHz, one-channel, 16-bit sound."""
        raise NotImplementedError
