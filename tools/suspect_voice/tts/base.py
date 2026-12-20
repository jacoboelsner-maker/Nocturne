"""What every voice gives back: audio, and when each sound in it is spoken."""
from __future__ import annotations

import io
import wave
from dataclasses import dataclass, field


class VoiceError(Exception):
    """The voice could not speak. `setup` is true when the player has to change
    something (a missing file, a bad key) and false for passing trouble."""

    def __init__(self, message: str, setup: bool = False):
        super().__init__(message)
        self.setup = setup


@dataclass
class Clip:
    pcm: bytes                       # 16-bit mono, little-endian
    rate: int
    phones: list | None = None       # (sound, start s, end s) in the voice model's alphabet, if it tells
    rough: bool = False              # true when the timings were estimated from the text
    synth_ms: float = 0.0
    backend: str = ""
    notes: dict = field(default_factory=dict)

    @property
    def seconds(self) -> float:
        return len(self.pcm) / 2 / self.rate

    def wav(self) -> bytes:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self.rate)
            w.writeframes(self.pcm)
        return buf.getvalue()


def pcm_from_wav(data: bytes) -> tuple[bytes, int]:
    with wave.open(io.BytesIO(data), "rb") as w:
        if w.getsampwidth() != 2:
            raise VoiceError("the voice service sent audio that is not 16-bit")
        frames = w.readframes(w.getnframes())
        if w.getnchannels() == 2:                   # keep the left channel
            frames = b"".join(frames[i:i + 2] for i in range(0, len(frames), 4))
        return frames, w.getframerate()
