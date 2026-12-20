"""The microphone, through the `sounddevice` package (MIT; it carries PortAudio for Windows).

Kept thin on purpose: this is the one part that cannot be tested without a sound card.
Everything above it takes frames from anything shaped like `Mic` (tests use `FakeMic`).
"""
from __future__ import annotations

from .stt.base import EarError
from .stt.whisper import use_local_packages
from .vad import FRAME_BYTES, RATE


def _sd():
    use_local_packages()
    try:
        import sounddevice
        return sounddevice
    except Exception as e:                  # not installed, or no sound system on this machine
        raise EarError("Microphones cannot be opened on this PC (run: python -m tools.suspect_ear.install).", setup=True) from e


def devices() -> list:
    """The microphones Windows offers, by name, the default first. Empty if there is none (or no sound system)."""
    try:
        sd = _sd()
        default_in = sd.default.device[0]
        api = sd.query_hostapis(sd.default.hostapi) if sd.default.hostapi is not None and sd.default.hostapi >= 0 else None
        found = []
        for i, d in enumerate(sd.query_devices()):
            if d.get("max_input_channels", 0) < 1:
                continue
            if api is not None and i not in api.get("devices", []):     # one sound system only: no name three times
                continue
            found.append({"id": i, "name": " ".join(str(d.get("name", "")).split())[:60], "default": i == default_in})
        return sorted(found, key=lambda d: not d["default"])
    except Exception:
        return []


class Mic:
    """An open microphone. `on_frame(bytes)` is called from the sound system's own thread, 50 times a second."""

    def __init__(self, on_frame, device: int | None = None):
        sd = _sd()

        def callback(data, count, when, status):
            raw = bytes(data)
            if len(raw) == FRAME_BYTES:
                on_frame(raw)

        try:
            self.stream = sd.RawInputStream(samplerate=RATE, blocksize=FRAME_BYTES // 2, channels=1, dtype="int16",
                                            device=device, callback=callback)
            self.stream.start()
        except Exception as e:
            raise EarError(f"The microphone could not be opened: {type(e).__name__}") from e

    def close(self) -> None:
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass


class FakeMic:
    """A microphone for tests: the test pushes the sound in itself."""
    opened = 0

    def __init__(self, on_frame, device=None):
        self.on_frame, self.device, self.closed = on_frame, device, False
        FakeMic.opened += 1

    def close(self) -> None:
        self.closed = True
