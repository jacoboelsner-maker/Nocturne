"""Finds speech in the microphone's sound: where an utterance starts and where it ends.

No model and no package: loudness against the room's own noise, measured as it goes.
That is enough for one voice close to a headset microphone, costs nothing, and can be
tested exactly. Sound is 16 kHz, one channel, 16-bit, in frames of 20 ms (640 bytes).

    seg = Segmenter(end_ms=700)
    for frame in frames:
        for kind, utterance in seg.feed(frame):
            ...     # "start", "pause", "resume", "end", "drop"

`pause` comes after a short silence, before the utterance is known to be over, so the
words can be worked out while waiting; `resume` says the speaker went on after all.
"""
from __future__ import annotations

import math
import sys
from array import array
from collections import deque
from dataclasses import dataclass, field

RATE = 16000
FRAME_MS = 20
FRAME_BYTES = RATE * FRAME_MS // 1000 * 2
SILENT_DB = -96.0

ON_DB = 12.0            # this far above the room's noise is a voice starting
OFF_DB = 6.0            # below this margin the voice has stopped
QUIETEST_VOICE_DB = -52.0   # nothing fainter than this starts an utterance, however quiet the room
ONSET = (4, 6)          # 4 loud frames within 6 (80 ms in 120): a click is not a word
PRE_ROLL_MS = 300       # kept from before the start, so a soft first consonant is not lost
MIN_VOICED_MS = 160     # less voice than this is a cough or a knock
MAX_MS = 25000          # one question; also the way out if the room is louder than the voice
SETTLE_FRAMES = 15      # 300 ms
PAUSE_MS = 240          # the silence after which the words are worked out early


def level_db(frame: bytes) -> float:
    """Loudness of a frame, in dB below full scale (0 is as loud as the format goes)."""
    a = array("h")
    a.frombytes(frame[:len(frame) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    if not a:
        return SILENT_DB
    power = sum(x * x for x in a) / len(a)
    return max(SILENT_DB, 10 * math.log10(power / (32768.0 * 32768.0))) if power > 0 else SILENT_DB


def peak(frame: bytes) -> int:
    a = array("h")
    a.frombytes(frame[:len(frame) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    return max((abs(x) for x in a), default=0)


def frames(pcm: bytes):
    """Cut sound into whole frames (a short tail is dropped)."""
    for i in range(0, len(pcm) - FRAME_BYTES + 1, FRAME_BYTES):
        yield pcm[i:i + FRAME_BYTES]


@dataclass
class Utterance:
    """One thing the player said: the sound, and for every frame how loud it was and whether it was voice."""
    pcm: bytearray = field(default_factory=bytearray)
    db: list = field(default_factory=list)
    voiced: list = field(default_factory=list)
    floor_db: float = -60.0
    clipped: int = 0            # frames that hit the top of the scale
    cut_in: bool = False        # begun while the suspect was still speaking
    held: bool = False          # spoken with the key held down

    @property
    def ms(self) -> int:
        return len(self.db) * FRAME_MS

    @property
    def voiced_ms(self) -> int:
        return sum(self.voiced) * FRAME_MS

    def copy(self) -> "Utterance":
        return Utterance(bytearray(self.pcm), list(self.db), list(self.voiced), self.floor_db, self.clipped, self.cut_in, self.held)

    def trimmed(self, keep_ms: int = 200) -> "Utterance":
        """Without the silence before the first voice and after the last (a little is kept)."""
        if not any(self.voiced):
            return Utterance(floor_db=self.floor_db, held=self.held, cut_in=self.cut_in)
        keep = keep_ms // FRAME_MS
        a = max(0, self.voiced.index(True) - keep)
        b = min(len(self.voiced), len(self.voiced) - self.voiced[::-1].index(True) + keep)
        return Utterance(bytearray(self.pcm[a * FRAME_BYTES:b * FRAME_BYTES]), self.db[a:b], self.voiced[a:b],
                         self.floor_db, self.clipped, self.cut_in, self.held)


class Segmenter:
    def __init__(self, end_ms: int = 700, floor_db: float | None = None, pause_ms: int = PAUSE_MS):
        self.end_ms, self.pause_ms = end_ms, min(pause_ms, end_ms)
        self.floor = -60.0 if floor_db is None else float(floor_db)
        # With no measured room to start from, the first moments are taken as the room, so a room
        # with a fan in it does not open as one endless question.
        self.settling = [] if floor_db is None else None
        self.level = SILENT_DB          # the last frame, for the meter
        self.pre = deque(maxlen=PRE_ROLL_MS // FRAME_MS)
        self.recent = deque(maxlen=ONSET[1])
        self.utt = None                 # the utterance being heard
        self.quiet_ms = 0
        self.paused = False
        self.holding = False

    # ------------------------------------------------------------------ the room's noise
    def _learn(self, db: float) -> None:
        """Follow the room: quickly down, slowly up, so a voice never becomes "the room"."""
        rate = 0.25 if db < self.floor else 0.02
        self.floor = max(-80.0, min(-30.0, self.floor + (db - self.floor) * rate))

    def _loud(self, db: float) -> bool:
        return db > max(self.floor + ON_DB, QUIETEST_VOICE_DB)

    def _voice(self, db: float) -> bool:
        return db > max(self.floor + OFF_DB, QUIETEST_VOICE_DB - 4)

    @property
    def hearing(self) -> bool:
        return self.utt is not None and not self.holding

    # ------------------------------------------------------------------ open microphone
    def feed(self, frame: bytes) -> list:
        db = self.level = level_db(frame)
        if self.holding:
            self._add(frame, db, self._voice(db))
            return [("end", self._take())] if self.utt.ms >= MAX_MS else []
        if self.settling is not None:
            self.settling.append(db)
            self.pre.append((frame, db))
            if len(self.settling) >= SETTLE_FRAMES:
                self.floor = max(-80.0, min(-30.0, sorted(self.settling)[len(self.settling) // 2]))
                self.settling = None
            return []
        if self.utt is None:
            self.recent.append(self._loud(db))
            if sum(self.recent) >= ONSET[0]:
                self.utt = Utterance(floor_db=self.floor)
                for f, d in self.pre:                       # what led up to it
                    self._add(f, d, self._voice(d))
                self._add(frame, db, True)
                self.pre.clear()
                self.recent.clear()
                self.quiet_ms, self.paused = 0, False
                return [("start", self.utt)]
            self.pre.append((frame, db))
            if not self._loud(db):
                self._learn(db)
            return []
        voice = self._voice(db)
        self._add(frame, db, voice)
        out = []
        if voice:
            self.quiet_ms = 0
            if self.paused:
                self.paused = False
                out.append(("resume", self.utt))
        else:
            self.quiet_ms += FRAME_MS
            if self.quiet_ms >= self.pause_ms and not self.paused and self.utt.voiced_ms >= MIN_VOICED_MS:
                self.paused = True
                out.append(("pause", self.utt.copy()))
        if self.quiet_ms >= self.end_ms or self.utt.ms >= MAX_MS:
            utt = self._take()
            if utt.ms >= MAX_MS:                            # it never went quiet: the room is that loud
                self.floor = min(-30.0, sorted(utt.db)[len(utt.db) // 4])
            out.append(("end" if utt.voiced_ms >= MIN_VOICED_MS else "drop", utt))
        return out

    def _add(self, frame: bytes, db: float, voice: bool) -> None:
        u = self.utt
        u.pcm += frame
        u.db.append(db)
        u.voiced.append(bool(voice))
        if peak(frame) >= 32700:
            u.clipped += 1

    def _take(self) -> Utterance:
        utt, self.utt = self.utt, None
        self.quiet_ms, self.paused, self.holding = 0, False, False
        return utt

    def reset(self) -> None:
        """Forget anything half heard (the microphone was shut, or the suspect began to speak)."""
        self.utt, self.quiet_ms, self.paused, self.holding = None, 0, False, False
        self.pre.clear()
        self.recent.clear()

    # ------------------------------------------------------------------ a key held down
    def press(self) -> None:
        """The talk key went down: everything until `release` is the question."""
        self.reset()
        self.utt = Utterance(floor_db=self.floor, held=True)
        self.holding = True

    def release(self) -> tuple:
        """The key came up. ("end", utterance) or ("drop", utterance) if no voice was in it."""
        if not self.holding:
            return ("drop", Utterance(floor_db=self.floor, held=True))
        utt = self._take().trimmed()
        return ("end" if utt.voiced_ms >= MIN_VOICED_MS else "drop", utt)
