"""How a question was said: pace, loudness, pauses, and whether it cut across the suspect.

    cues = tone.measure(utterance, "Where were you at a quarter to eleven?", baseline)
    -> {"loud": "raised", "pace": "fast", "halting": False, "cut_in": True, ...numbers}

Everything is judged against the player's own usual voice (`Baseline`), which starts from
the microphone check and follows the night, so a naturally loud or quick speaker is not
"shouting" all evening. The labels are what the suspects' side reads (tools/suspect_brain,
`manner`); the numbers are for the reports. This is manner only: it never decides what a
suspect admits.
"""
from __future__ import annotations

from .vad import FRAME_MS, Utterance

RAISED_DB = 6.0         # this much above the player's usual level is a raised voice
SOFT_DB = -7.0
FAST, SLOW = 1.25, 0.72     # against the player's usual pace
FAST_FLOOR, SLOW_CEIL = 195.0, 115.0    # and never called fast below, or slow above, these words a minute
USUAL_WPM = 165.0       # where "usual" starts, until this player has been heard (short questions run quick)
PACE_AFTER = 3          # questions heard before pace is judged at all
MIN_WORDS = 5           # pace means nothing on "And then?"
GAP_MS = 400            # a silence inside the question this long is a pause
LONG_GAP_MS = 1100


def _median(values: list) -> float:
    s = sorted(values)
    return s[len(s) // 2] if s else 0.0


class Baseline:
    """The player's usual voice. Starts unsure; the microphone check and each question teach it."""

    def __init__(self, voice_db: float | None = None, wpm: float | None = None):
        self.voice_db, self.wpm = voice_db, wpm or USUAL_WPM
        self.heard = 0 if voice_db is None else 3       # how much it has to go on
        self.paced = PACE_AFTER if wpm else 0

    def learn(self, voice_db: float, wpm: float | None) -> None:
        if self.voice_db is None:
            self.voice_db = voice_db
        else:                                           # slowly: one shouted question must not become "usual"
            self.voice_db += (voice_db - self.voice_db) * 0.15
        if wpm:
            self.wpm += (max(80.0, min(240.0, wpm)) - self.wpm) * 0.15
            self.paced += 1
        self.heard += 1


def gaps(utt: Utterance) -> list:
    """The silences inside the question, in ms (not the quiet before the first word or after the last)."""
    out, run, started = [], 0, False
    for v in utt.voiced:
        if v:
            if started and run * FRAME_MS >= GAP_MS:
                out.append(run * FRAME_MS)
            run, started = 0, True
        else:
            run += 1
    return out


def measure(utt: Utterance, text: str, baseline: Baseline) -> dict:
    words = len(text.split())
    voiced = [d for d, v in zip(utt.db, utt.voiced) if v]
    voice_db = _median(voiced) if voiced else utt.floor_db
    pauses = gaps(utt)
    # Pace over the time spent speaking, pauses left out: stopping to think is not speaking slowly.
    first = utt.voiced.index(True) if any(utt.voiced) else 0
    last = len(utt.voiced) - utt.voiced[::-1].index(True) if any(utt.voiced) else 0
    speaking_ms = max(FRAME_MS, (last - first) * FRAME_MS - sum(pauses))
    wpm = words / (speaking_ms / 60000.0) if words else 0.0

    loud = "level"
    if baseline.voice_db is not None and baseline.heard >= 2:       # no judging a voice heard once
        rise = voice_db - baseline.voice_db
        loud = "raised" if rise >= RAISED_DB else "soft" if rise <= SOFT_DB else "level"
    pace = "even"
    if words >= MIN_WORDS and baseline.paced >= PACE_AFTER:
        if wpm >= max(FAST_FLOOR, baseline.wpm * FAST):
            pace = "fast"
        elif wpm <= min(SLOW_CEIL, baseline.wpm * SLOW):
            pace = "slow"
    halting = len(pauses) >= 2 or any(p >= LONG_GAP_MS for p in pauses)
    out = {"loud": loud, "pace": pace, "halting": halting, "cut_in": bool(utt.cut_in),
           "voice_db": round(voice_db, 1), "wpm": round(wpm), "words": words, "pauses": len(pauses),
           "longest_pause_ms": max(pauses, default=0), "ms": utt.ms}
    baseline.learn(voice_db, wpm if words >= MIN_WORDS else None)
    return out


def labels(cues: dict | None) -> list:
    """The few words that travel to the suspects' side."""
    if not isinstance(cues, dict):
        return []
    out = [cues[k] for k in ("loud", "pace") if cues.get(k) in ("raised", "soft", "fast", "slow")]
    return out + [k for k in ("halting", "cut_in") if cues.get(k) is True]
