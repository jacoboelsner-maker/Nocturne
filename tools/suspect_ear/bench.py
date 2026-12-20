"""How fast and how well the recogniser hears, on recorded questions.

    python -m tools.suspect_ear.bench --wavs DIR [--models whisper-tiny.en whisper-base.en] [--snr 15] [--out report.md]

DIR holds 16 kHz one-channel 16-bit .wav files; a .txt of the same name beside each is what
was really said. Prints, per model: how long a question takes to turn into words (median and
slowest), that time against the length of the sound, and how many words came out wrong after
the name rules of fix.py (and before them). --snr adds hiss that many dB below the voice,
to stand in for a poor microphone. The game's wait is this time plus the silence that ends a
question (Settings, "Wait before answering").
"""
from __future__ import annotations

import argparse
import random
import re
import statistics
import struct
import time
import wave
from pathlib import Path

from . import fix, stt, vad


def read_wav(path: Path) -> bytes:
    with wave.open(str(path)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (16000, 1, 2):
            raise ValueError(f"{path.name}: must be 16 kHz, one channel, 16-bit")
        return w.readframes(w.getnframes())


def with_hiss(pcm: bytes, snr_db: float, seed: int = 1) -> bytes:
    voiced = [vad.level_db(f) for f in vad.frames(pcm)]
    voice = statistics.median(sorted(voiced)[len(voiced) // 2:]) if voiced else -30.0
    amp = 32768 * 10 ** ((voice - snr_db) / 20) * 1.73      # even noise of this peak has that level
    rng = random.Random(seed)
    n = len(pcm) // 2
    samples = struct.unpack("<%dh" % n, pcm[:n * 2])
    return struct.pack("<%dh" % n, *(max(-32768, min(32767, int(s + rng.uniform(-amp, amp)))) for s in samples))


def words(text: str) -> list:
    return re.sub(r"[^a-z0-9' ]+", " ", text.lower().replace("’", "'")).split()


def errors(said: str, heard: str) -> int:
    """Words wrong, missing or added (the usual word error count)."""
    a, b = words(said), words(heard)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def run(model: str, clips: list, snr: float | None) -> dict:
    rec = stt.make(model)
    t0 = time.perf_counter()
    rec.warm()
    load = time.perf_counter() - t0
    rows, wrong, wrong_raw, total = [], 0, 0, 0
    for name, pcm, said in clips:
        sound = with_hiss(pcm, snr) if snr is not None else pcm
        h = rec.hear(sound)
        fixed = fix.tidy(h.text)
        e = errors(said, fixed)
        wrong, wrong_raw, total = wrong + e, wrong_raw + errors(said, h.text), total + len(words(said))
        rows.append({"clip": name, "seconds": len(pcm) / 32000, "ms": h.ms, "said": said, "heard": h.text, "fixed": fixed, "errors": e})
    ms = sorted(r["ms"] for r in rows)
    return {"model": rec.name, "load_s": load, "median_ms": statistics.median(ms), "p95_ms": ms[min(len(ms) - 1, int(len(ms) * 0.95))],
            "max_ms": ms[-1], "ratio": sum(r["ms"] for r in rows) / 1000 / sum(r["seconds"] for r in rows),
            "wer": wrong / max(1, total), "wer_raw": wrong_raw / max(1, total), "rows": rows}


def report(results: list, snr, threads: int) -> str:
    out = ["# Recogniser bench", "",
           f"{len(results[0]['rows'])} questions, {threads} processor threads" + (f", hiss {snr:g} dB under the voice" if snr is not None else ", clean sound") + ".", "",
           "| Model | Loads in | Words out: median | 95th | slowest | Time per second of sound | Words wrong | before the name rules |",
           "|---|---|---|---|---|---|---|---|"]
    for r in results:
        out.append(f"| {r['model']} | {r['load_s']:.1f} s | {r['median_ms']:.0f} ms | {r['p95_ms']:.0f} ms | {r['max_ms']:.0f} ms | "
                   f"{r['ratio']:.2f} s | {r['wer'] * 100:.1f}% | {r['wer_raw'] * 100:.1f}% |")
    for r in results:
        missed = [x for x in r["rows"] if x["errors"]]
        out += ["", f"## {r['model']}: {len(missed)} of {len(r['rows'])} questions with a wrong word", ""]
        out += [f"- said \"{x['said']}\" heard \"{x['heard']}\"" + (f" used \"{x['fixed']}\"" if x["fixed"] != x["heard"] else "") for x in missed]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Time and score the speech recogniser on recorded questions.")
    ap.add_argument("--wavs", required=True)
    ap.add_argument("--models", nargs="+", default=["whisper-base.en"])
    ap.add_argument("--snr", type=float, default=None)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    clips = []
    for wav in sorted(Path(args.wavs).glob("*.wav")):
        txt = wav.with_suffix(".txt")
        if txt.is_file():
            clips.append((wav.stem, read_wav(wav), txt.read_text(encoding="utf-8").strip()))
    if not clips:
        raise SystemExit("no .wav with a .txt beside it in " + args.wavs)
    from .stt.whisper import threads
    text = report([run(m, clips, args.snr) for m in args.models], args.snr, threads())
    print(text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
