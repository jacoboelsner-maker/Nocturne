"""Puts the speech recogniser on this PC, inside the repo folder and nowhere else.

    python -m tools.suspect_ear.install            the two packages and the speech model
    python -m tools.suspect_ear.install --check    only say what is there and whether it works

Nothing is installed into Windows, Unreal or the Python that runs this:

    ear_models/site/                          sherpa-onnx (Apache 2.0) and sounddevice (MIT), by pip --target
    ear_models/sherpa-onnx-whisper-base.en/   OpenAI's Whisper "base" English model (MIT), 160 MB, three files

The model comes from the sherpa-onnx project's release page on GitHub (208 MB to fetch), and every
model file is checked against the fingerprints below before it is used. The two packages are pinned
by version, not by fingerprint (task EAR-8). `ear_models/` is not in Git.
Run it with the Python that runs the helper (tools\\start_brain.ps1 uses the one inside Unreal).
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from .stt import whisper

PACKAGES = ["sherpa-onnx==2.0.4", "sounddevice==0.5.6"]
MODEL = "sherpa-onnx-whisper-base.en"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{MODEL}.tar.bz2"
ARCHIVE_SHA256 = "475bc7052ce299c007f6d5d5407ba8601f819a2867f6eecee510ed17df581542"
FILES = {   # the only three files taken out of the archive
    "base.en-encoder.int8.onnx": "ef6b936f4c9b1d90a3b68634b60c4ed8576b26172b33c2535ec0e933c9edb823",
    "base.en-decoder.int8.onnx": "f7162ad6db2dbef16cfaeaa7f945b9d7dd9c1b8d472f6aca82f2273d185e4d41",
    "base.en-tokens.txt": "306cd27f03c1a714eca7108e03d66b7dc042abe8c258b44c199a7ed9838dd930",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def model_ok(folder: Path) -> bool:
    return all((folder / name).is_file() and sha256(folder / name) == want for name, want in FILES.items())


def fetch_model(folder: Path, url: str = URL, opener=urllib.request.urlopen) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        archive = Path(tmp) / "model.tar.bz2"
        with opener(url, timeout=60) as r, open(archive, "wb") as f:
            while True:
                block = r.read(1 << 20)
                if not block:
                    break
                f.write(block)
        if sha256(archive) != ARCHIVE_SHA256:
            raise SystemExit("The downloaded speech model is not the file expected (wrong fingerprint). Nothing was installed.")
        with tarfile.open(archive, "r:bz2") as tar:
            for name in FILES:                          # by exact name: nothing else in the archive is written anywhere
                member = tar.getmember(f"{MODEL}/{name}")
                if not member.isfile():
                    raise SystemExit("The speech model archive is not shaped as expected. Nothing was installed.")
                with tar.extractfile(member) as src, open(Path(tmp) / name, "wb") as dst:
                    while True:
                        block = src.read(1 << 20)
                        if not block:
                            break
                        dst.write(block)
        for name, want in FILES.items():
            if sha256(Path(tmp) / name) != want:
                raise SystemExit(f"{name} is not the file expected (wrong fingerprint). Nothing was installed.")
        for name in FILES:
            (Path(tmp) / name).replace(folder / name)


def packages_ok() -> bool:
    """Both packages are there. (Whether a microphone opens is another matter: `report` says.)"""
    whisper.use_local_packages()
    import importlib.util
    try:
        return all(importlib.util.find_spec(name) is not None for name in ("sherpa_onnx", "sounddevice"))
    except Exception:
        return False


def install_packages() -> None:
    site = whisper.packages_dir()
    site.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pip", "install", "--target", str(site), "--upgrade", "--only-binary=:all:", "--disable-pip-version-check"] + PACKAGES
    if subprocess.run(cmd).returncode != 0:
        raise SystemExit("pip could not fetch the packages. If this Python has no pip: python -m ensurepip, then run this again.")


def report() -> bool:
    folder = whisper.models_dir() / MODEL
    have_packages, have_model = packages_ok(), model_ok(folder)
    print(f"packages (sherpa-onnx, sounddevice): {'ready' if have_packages else 'MISSING'}   in {whisper.packages_dir()}")
    print(f"speech model: {'ready' if have_model else 'MISSING'}   in {folder}")
    if not (have_packages and have_model):
        return False
    from . import mic, stt
    rec = stt.make("whisper-base.en")
    rec.warm()
    found = mic.devices()
    print(f"recogniser: loads, {whisper.threads()} processor threads, no graphics card")
    print("microphones: " + (", ".join(d["name"] + (" (Windows default)" if d["default"] else "") for d in found) or "NONE FOUND"))
    return True


def main():
    ap = argparse.ArgumentParser(description="Install Nocturne's speech recogniser into ear_models/ in the repo.")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not args.check:
        if not packages_ok():
            install_packages()
        folder = whisper.models_dir() / MODEL
        if not model_ok(folder):
            print("Fetching the speech model (208 MB)...")
            fetch_model(folder)
    sys.exit(0 if report() else 1)


if __name__ == "__main__":
    main()
