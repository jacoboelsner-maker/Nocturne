"""Per-suspect voice settings: the casting briefs of docs/VOICES.md turned into numbers.

One table per suspect, read by every speech backend:

    kokoro    the on-device voice (the default): which stock voices are blended,
              which English it starts from, which accent rules are applied
    gemini    the optional online voice on the player's own key: voice name and
              the style sentence sent with every line
    registers pace, loudness, how wide the mouth opens and the silence between
              sentences, for calm, evasive, caught and cracking
    face      how much of a reaction leaks, and which way the terrace and door are
    contact   (in a register) how much of the time the eyes stay on the detective, where the
              voice bible fixes it: Enzo "never looks away", Nico cracking "holds the detective's eyes"

NOBODY HAS HEARD THESE YET. The blends and accent rules are first guesses from
the voice model's own notes on its voices. `python -m tools.suspect_voice.audition`
renders every suspect's audition lines so a person can listen and change this file.

The words-a-minute figures are not typed here: they are read out of the voice
bible (tools/suspect_brain/voice.py), so the two cannot drift apart.
"""
from __future__ import annotations

import re

from ..suspect_brain import voice as bible

REGISTERS = bible.STATES            # calm, evasive, caught, cracking

# Words a minute the on-device voice speaks at speed 1.0, measured per suspect by
# `python -m tools.suspect_voice.bench --calibrate` on the audition lines.
BASE_WPM = {"lucia": 193.0, "nico": 181.0, "enzo": 196.0}       # measured 2026-12-20
SPEED_LIMITS = (0.62, 1.30)         # outside this the voice model starts to slur or drawl

CASTING = {
    "lucia": {
        # Warm contralto with smoke in it: the Italian woman for the vowels, a warm
        # American voice for body, a breathy one for the smoke.
        "kokoro": {"blend": {"if_sara": 0.50, "af_bella": 0.30, "af_nicole": 0.20},
                   "english": "en-gb", "pitch": 0.96,
                   "accent": ["tap_r", "open_a"]},
        "gemini": {"voice": "Sulafat",   # "Warm"
                   "style": "A Roman film star of 47, a warm low contralto with a little smoke in it, "
                            "Italian-accented English, close to the microphone, unhurried."},
        "registers": {
            "calm":     {"gain": 1.00, "mouth": 1.00, "gap_ms": 220, "style": "amused, warm, a smile in the sound, long legato phrases"},
            "evasive":  {"gain": 1.00, "mouth": 1.05, "gap_ms": 140, "style": "a shade brighter and quicker, the laugh comes early"},
            "caught":   {"gain": 0.90, "mouth": 0.80, "gap_ms": 420, "contact": 1.0, "style": "flat and dry, cold, hard consonants, every sentence closed"},
            "cracking": {"gain": 0.72, "mouth": 0.65, "gap_ms": 750, "contact": 0.92, "style": "near a whisper, afraid, the voice drops at the end of every line"},
        },
        "face": {"leak": 0.55, "terrace_yaw": 1, "door_yaw": -1},
    },
    "nico": {
        # Light quick tenor, raw: the Italian man with an upbeat young American.
        "kokoro": {"blend": {"im_nicola": 0.60, "am_puck": 0.40},
                   "english": "en-us", "pitch": 1.03,
                   "accent": ["tap_r", "open_a", "tense_i", "stop_th"]},
        "gemini": {"voice": "Fenrir",    # "Excitable"
                   "style": "A Neapolitan man of 31, a light quick tenor with some gravel, "
                            "Italian-accented English learned at work, alive and raw."},
        "registers": {
            "calm":     {"gain": 1.00, "mouth": 1.10, "gap_ms": 120, "style": "quick, bitter, funny, words crowding each other"},
            "evasive":  {"gain": 1.08, "mouth": 1.20, "gap_ms": 70,  "style": "faster and rising in pitch, breath snatched, defensive"},
            "caught":   {"gain": 0.85, "mouth": 0.85, "gap_ms": 500, "style": "a dead stop, then short and thin"},
            "cracking": {"gain": 0.80, "mouth": 0.80, "gap_ms": 800, "contact": 1.0, "style": "a full tone lower, slow, even, with real silences"},
        },
        "face": {"leak": 1.00, "terrace_yaw": 1, "door_yaw": -1},
    },
    "enzo": {
        # Dry warm baritone, lightly smoked, 64: an older British man, the Italian man and a deep American.
        "kokoro": {"blend": {"bm_george": 0.45, "im_nicola": 0.30, "am_onyx": 0.25},
                   "english": "en-gb", "pitch": 0.93,
                   "accent": ["tap_r"]},
        "gemini": {"voice": "Gacrux",    # "Mature"
                   "style": "A Milanese gentleman of 64, a dry warm baritone, educated Italian-accented English, "
                            "never hurried, never raised."},
        "registers": {
            "calm":     {"gain": 1.00, "mouth": 0.85, "gap_ms": 320, "style": "warm, even, a smile in the pauses"},
            "evasive":  {"gain": 0.96, "mouth": 0.82, "gap_ms": 340, "contact": 1.0, "style": "the same pace exactly, a shade softer"},
            "caught":   {"gain": 0.95, "mouth": 0.80, "gap_ms": 450, "style": "warmer if anything, a little rueful"},
            "cracking": {"gain": 0.82, "mouth": 0.70, "gap_ms": 900, "style": "a little hoarse, flat and tired, no smile in it"},
        },
        "face": {"leak": 0.25, "terrace_yaw": -1, "door_yaw": 1},
    },
}

# Heard and never seen (DECISIONS.md D36): Arturo speaks three lines of his toast over black at
# the start of the game, and nothing else. A fourth voice for those lines only: no face, no
# registers beyond the one, no place in the interviews. NOBODY HAS HEARD THIS EITHER; the pace
# of the blend at speed 1.0 is a guess until `bench --calibrate` has measured it.
HEARD = {
    "arturo": {
        # A host of 61 holding a table: a big, pleased, rounded bass-baritone, the Italian man
        # for the vowels over two deep stock voices. Slower than anyone alive in the house.
        "wpm": 118.0, "base_wpm": 190.0,
        "kokoro": {"blend": {"im_nicola": 0.40, "am_michael": 0.35, "bm_lewis": 0.25},
                   "english": "en-gb", "pitch": 0.90,
                   "accent": ["tap_r", "open_a"]},
        "gemini": {"voice": "Charon",    # "Informative"
                   "style": "An Italian perfume tycoon of 61 giving a toast at his own dinner table, a big warm "
                            "bass-baritone, Italian-accented English, theatrical and enjoying every word."},
        "registers": {
            "calm": {"gain": 1.00, "mouth": 1.00, "gap_ms": 380, "style": "a toast to a table of friends, glass in hand, relishing the joke"},
        },
        "face": None,
    },
}


def cast(name: str) -> dict:
    """The voice table for a suspect, or for someone only heard."""
    return CASTING[name] if name in CASTING else HEARD[name]


def base_wpm(name: str) -> float:
    return BASE_WPM[name] if name in BASE_WPM else HEARD[name]["base_wpm"]


_WPM = re.compile(r"(\d{2,3})(?: to (\d{2,3}))? words a minute")


def wpm(suspect: str, register: str) -> float:
    """The pace the voice bible asks for. Enzo's evasive register says "the same pace
    exactly", so a register with no figure takes the calm one."""
    if suspect in HEARD:                 # not in the voice bible: never interviewed
        return HEARD[suspect]["wpm"]
    states = bible.VOICES[suspect]["states"]
    m = _WPM.search(states[register]["delivery"]) or _WPM.search(states["calm"]["delivery"])
    lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
    return (lo + hi) / 2


def speed(suspect: str, register: str) -> float:
    """The on-device voice's speed setting for this register, inside its safe range."""
    lo, hi = SPEED_LIMITS
    return round(max(lo, min(hi, wpm(suspect, register) / base_wpm(suspect))), 3)


def settings(suspect: str, register: str) -> dict:
    """Everything a backend needs to say one line."""
    c = cast(suspect)
    reg = c["registers"][register if register in c["registers"] else "calm"]
    return {"suspect": suspect, "register": register, "wpm": wpm(suspect, register),
            "speed": speed(suspect, register), **reg,
            "kokoro": c["kokoro"], "gemini": c["gemini"], "face": c["face"]}
