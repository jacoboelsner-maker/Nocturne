"""Whisper on this PC's processor, through sherpa-onnx (Apache 2.0). No graphics card is used.

The model is the English "base" Whisper, in its small 8-bit form (about 160 MB on disk). It
is looked for in `ear_models/` in the repo, or the folder named by NOCTURNE_EAR_MODELS;
`python -m tools.suspect_ear.install` puts it there. NOCTURNE_EAR_MODEL picks another size
(tiny.en, base.en, small.en) and NOCTURNE_EAR_THREADS how many processor threads it may use.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from array import array
from pathlib import Path

from .base import EarError, Heard, Recogniser

REPO = Path(__file__).resolve().parents[3]
DEFAULT_MODEL = "base.en"
MIN_SAMPLES = 16000 * 2


def models_dir() -> Path:
    return Path(os.environ.get("NOCTURNE_EAR_MODELS") or REPO / "ear_models")


def packages_dir() -> Path:
    return models_dir() / "site"


def use_local_packages() -> None:
    """The installer keeps the two packages in ear_models/site, so nothing is installed into Windows or Unreal."""
    site = str(packages_dir())
    if packages_dir().is_dir() and site not in sys.path:
        sys.path.append(site)


def threads() -> int:
    """Half the processor, at most four: the game needs the rest."""
    asked = os.environ.get("NOCTURNE_EAR_THREADS", "")
    if asked.isdigit() and int(asked) > 0:
        return int(asked)
    return max(1, min(4, (os.cpu_count() or 2) // 2))


class WhisperRecogniser(Recogniser):
    def __init__(self, model: str | None = None, folder: Path | None = None):
        self.model = model or os.environ.get("NOCTURNE_EAR_MODEL") or DEFAULT_MODEL
        self.name = "whisper-" + self.model
        self.folder = Path(folder) if folder else models_dir() / ("sherpa-onnx-whisper-" + self.model)
        self.rec = None
        self.lock = threading.Lock()        # one question at a time through the model

    def files(self) -> dict:
        f = self.folder
        return {"encoder": f / f"{self.model}-encoder.int8.onnx", "decoder": f / f"{self.model}-decoder.int8.onnx",
                "tokens": f / f"{self.model}-tokens.txt"}

    def present(self) -> bool:
        import importlib.util
        use_local_packages()
        try:
            if importlib.util.find_spec("sherpa_onnx") is None:
                return False
        except Exception:
            return False
        return all(p.is_file() for p in self.files().values())

    def warm(self) -> None:
        with self.lock:
            if self.rec is not None:
                return
            use_local_packages()
            try:
                import sherpa_onnx
            except Exception as e:
                raise EarError("The speech recogniser is not installed on this PC (run: python -m tools.suspect_ear.install).", setup=True) from e
            files = self.files()
            missing = [p.name for p in files.values() if not p.is_file()]
            if missing:
                raise EarError(f"The speech model is missing from {self.folder} (run: python -m tools.suspect_ear.install).", setup=True)
            try:
                self.rec = sherpa_onnx.OfflineRecognizer.from_whisper(
                    encoder=str(files["encoder"]), decoder=str(files["decoder"]), tokens=str(files["tokens"]),
                    language="en", task="transcribe", num_threads=threads(), provider="cpu")
            except Exception as e:
                raise EarError(f"The speech model could not be loaded: {type(e).__name__}", setup=True) from e
            self._run(b"")                  # the first run is slow: have it now, on two seconds of nothing

    def _run(self, pcm: bytes) -> str:
        a = array("h")
        a.frombytes(pcm[:len(pcm) // 2 * 2])
        if len(a) < MIN_SAMPLES:            # the model allows a few words per second of sound: "And then?" needs room
            a.extend([0] * (MIN_SAMPLES - len(a)))
        if sys.byteorder == "big":
            a.byteswap()
        stream = self.rec.create_stream()
        stream.accept_waveform(16000, [x / 32768.0 for x in a])
        self.rec.decode_stream(stream)
        return stream.result.text or ""

    def hear(self, pcm: bytes) -> Heard:
        self.warm()
        t0 = time.perf_counter()
        with self.lock:
            try:
                text = self._run(pcm)
            except Exception as e:
                raise EarError(f"The speech recogniser failed: {type(e).__name__}") from e
        return Heard(text.strip(), (time.perf_counter() - t0) * 1000)
