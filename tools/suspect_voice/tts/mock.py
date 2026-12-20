"""A stand-in voice: a hum that rises and falls where the words would be.

It proves the plumbing and the timing sums with no voice model installed. It
says nothing about how a real voice sounds or how fast one is.
"""
from __future__ import annotations

import array
import math
import time

from .. import casting, text as words
from .base import Clip

RATE = 16000


class MockVoice:
    name = "mock"
    local = True

    def __init__(self, seconds_per_second: float = 0.0):
        # How long it pretends to work, per second of audio made (0.25 is like the real one).
        self.cost = seconds_per_second

    def warm(self) -> None:
        pass

    def say(self, text: str, suspect: str, register: str = "calm") -> Clip:
        t0 = time.perf_counter()
        s = casting.settings(suspect, register)
        pace = 150.0 / s["wpm"]
        phones, at = [], 0.03
        for sound, d in words.rough_phones(words.spoken(text)):
            phones.append((sound, at, at + d * pace))
            at += d * pace
        seconds = at + 0.03
        pitch = {"lucia": 190.0, "nico": 140.0, "enzo": 105.0, "arturo": 90.0}.get(suspect, 150.0)
        samples = array.array("h", bytes(2 * int(seconds * RATE)))
        for sound, start, end in phones:
            if sound == "_":
                continue
            loud = (9000 if sound.lstrip("'") in "AEIOU" else 2500) * s["gain"]
            a, b = int(start * RATE), min(len(samples), int(end * RATE))
            for i in range(a, b):
                edge = min(1.0, (i - a) / 80, (b - i) / 80)
                samples[i] = int(loud * edge * math.sin(2 * math.pi * pitch * i / RATE))
        if self.cost:
            time.sleep(self.cost * seconds)
        return Clip(samples.tobytes(), RATE, phones, rough=True,
                    synth_ms=(time.perf_counter() - t0) * 1000, backend=self.name)
