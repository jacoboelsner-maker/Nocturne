"""A stand-in recogniser for tests: says the lines it was given, in order."""
from __future__ import annotations

from .base import Heard, Recogniser


class MockRecogniser(Recogniser):
    name = "mock"

    def __init__(self, lines=()):
        self.lines, self.calls = list(lines), 0

    def hear(self, pcm: bytes) -> Heard:
        self.calls += 1
        return Heard(self.lines.pop(0) if self.lines else "Where were you at a quarter to eleven?", 1.0)
