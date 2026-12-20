"""The on-device voice: Kokoro-82M through ONNX Runtime. Free, no key, no internet.

    pip install kokoro-onnx
    model files (once): kokoro-v1.0.onnx (310 MB) and voices-v1.0.bin (27 MB) from
    https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1
    put them in the folder named by NOCTURNE_VOICE_DIR (default: voice_models/ beside the repo's tools/)

Licences (checked 2026-12-20; see docs/VOICE_PIPELINE.md): the model weights are
Apache 2.0, kokoro-onnx and ONNX Runtime are MIT. The step that turns English
words into sounds uses espeak-ng, which is GPL-3; that needs a decision before
release and is written up in the same document.

Per suspect (casting.py): a blend of the model's stock voices, the English it
starts from, a small pitch shift, a pace from the voice bible, and accent rules
applied to the sounds before they are spoken. Italian words are spoken with
Italian sounds. The model reports how long each sound lasts, which is what
drives the lip sync.
"""
from __future__ import annotations

import os
import re
import threading
import time

from .. import casting, text as words
from .base import Clip, VoiceError

MODEL, VOICES = "kokoro-v1.0.onnx", "voices-v1.0.bin"

# Accent rules, applied to the sounds of the English words only. Each is a list of
# (pattern, replacement) on the model's sound alphabet. Small on purpose: an accent
# that is noticed is a caricature (the briefs say "never comic").
ACCENT = {
    "tap_r":   [(r"ɹ", "ɾ"), (r"ɚ", "əɾ"), (r"ɜː?ɾ?", "ɛɾ")],      # the soft Italian r
    "open_a":  [(r"æ", "a"), (r"ʌ", "a")],                          # "cat" and "cut" toward "a"
    "tense_i": [(r"ɪ(?!ŋ)", "i")],                                  # "ship" toward "sheep"
    "stop_th": [(r"θ", "t"), (r"ð", "d")],                          # "this" toward "dis"
}


def default_dir() -> str:
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    return os.environ.get("NOCTURNE_VOICE_DIR") or os.path.join(here, "voice_models")


class KokoroVoice:
    name = "kokoro"
    local = True            # nothing leaves this PC

    def __init__(self, model_dir: str | None = None, model: str = MODEL, accent: str | None = None):
        self.dir, self.model = model_dir or default_dir(), model
        self.accent = accent            # None: the casting table. "none", or rule names joined by "+", for auditions.
        self._k = None
        self._styles: dict = {}
        self._lock = threading.Lock()   # one sentence at a time: the model already uses every core

    def warm(self) -> None:
        if self._k is not None:
            return
        try:
            from kokoro_onnx import Kokoro
        except ImportError as e:
            raise VoiceError("the on-device voice is not installed (pip install kokoro-onnx)", setup=True) from e
        model, voices = os.path.join(self.dir, self.model), os.path.join(self.dir, VOICES)
        for path in (model, voices):
            if not os.path.exists(path):
                raise VoiceError(f"voice model file missing: {path}", setup=True)
        self._k = Kokoro(model, voices)
        if not self._k.has_timings:
            raise VoiceError("this voice model file does not report timings; use kokoro-v1.0.onnx from model-files-v1.1", setup=True)
        # The first sentence through a fresh model is slow. Spend that now, not on the player.
        self._k.create_timed("mˈa", self._k.get_voice_style("af_heart"), 1.0, is_phonemes=True)

    def style(self, suspect: str):
        """The suspect's voice: a weighted blend of stock voices."""
        if suspect not in self._styles:
            blend = casting.CASTING[suspect]["kokoro"]["blend"]
            total = sum(blend.values())
            self._styles[suspect] = sum(self._k.get_voice_style(v) * (w / total) for v, w in blend.items())
        return self._styles[suspect]

    def sounds(self, text: str, suspect: str) -> str:
        """The line as sounds: English through the suspect's accent, Italian as Italian."""
        cfg = casting.CASTING[suspect]["kokoro"]
        rules = cfg["accent"] if self.accent is None else [r for r in self.accent.split("+") if r in ACCENT]
        out = []
        for lang, piece in words.spans(words.spoken(text)):
            lead, trail = piece[:len(piece) - len(piece.lstrip())], piece[len(piece.rstrip()):]
            if not piece.strip(" ,;:.!?…\"'"):
                out.append(piece)
                continue
            ph = self._k.tokenizer.phonemize(piece.strip(), "it" if lang == "it" else cfg["english"])
            if lang == "en":
                for rule in rules:
                    for pattern, repl in ACCENT[rule]:
                        ph = re.sub(pattern, repl, ph)
            out.append(lead + ph + trail)
        return re.sub(r"\s+", " ", "".join(out)).replace("ɾɾ", "ɾ").strip()

    def say(self, text: str, suspect: str, register: str = "calm") -> Clip:
        import numpy as np
        self.warm()
        s = casting.settings(suspect, register)
        pitch = s["kokoro"]["pitch"]
        # Pitch is shifted by playing the audio a little slower or faster, so the model is asked
        # for the opposite change of pace and the line still lands on the voice bible's tempo.
        speed = max(0.5, min(2.0, s["speed"] / pitch))
        # A register slower than the model can speak cleanly gets its slowness from longer breaths.
        breath = max(1.0, casting.SPEED_LIMITS[0] * casting.BASE_WPM[suspect] / s["wpm"]) ** 2
        t0 = time.perf_counter()
        with self._lock:
            sounds = self.sounds(text, suspect)
            if not sounds:
                raise VoiceError(f"nothing to say in {text!r}")
            audio, rate, timings = self._k.create_timed(sounds, self.style(suspect), speed, is_phonemes=True,
                                                        trim=True, sentence_pause=0.22 * breath,
                                                        clause_pause=0.10 * breath)
        phones = [(t.phoneme, t.start / pitch, t.end / pitch) for t in timings]
        if pitch != 1.0:
            n = int(len(audio) / pitch)
            audio = np.interp(np.arange(n) * pitch, np.arange(len(audio)), audio)
        audio = np.clip(audio * s["gain"] * 0.95, -1.0, 1.0)
        pcm = (audio * 32767).astype("<i2").tobytes()
        return Clip(pcm, rate, phones, synth_ms=(time.perf_counter() - t0) * 1000, backend=self.name,
                    notes={"sounds": sounds, "speed": round(speed, 3)})
