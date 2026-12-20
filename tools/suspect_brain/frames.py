"""A light record of how smoothly the game is drawing, for the released game.

The Shipping build has no `stat unit`. So once a second the game tells the
helper how the last second went (four numbers it counts itself), and the helper
writes one line to a file, with what the game cannot know: whether a suspect was
answering at that moment, and which AI model was answering. That is the question
this exists for: do frames dip while the suspect's model has the graphics card?

    POST /bp/frames?n=<frames>&s=<seconds>&worst=<longest frame, seconds>&slow=<frames over 33 ms>
    answers "frames<t>on" or "frames<t>off"; on "off" the game stops telling.

Off unless asked for, so a player's PC writes nothing:

    set NOCTURNE_FRAME_LOG=1            before Play Nocturne.cmd (or --frame-log on the server)
    set NOCTURNE_FRAME_LABEL=12b        any word, to tell one run from another in the report

The file is `frames.csv` beside the settings (%APPDATA%\\Nocturne). Read it with:

    python -m tools.suspect_brain.frames                 the table, by run and by answering or not
    python -m tools.suspect_brain.frames FILE --json

"Answering" is known for the game's own questions (/bp/turn). A question asked through the
voice server or the JSON door is not marked.

What it cannot tell: the game counts game time between frames, so a hitch
longer than the engine's own limit on one step is recorded as that limit, and
nothing is counted while the game is paused. For the exact picture use the
Development build's `stat unit` (docs/release/PERF_MEASURE_ON_PC.md).

Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import threading
import time
from pathlib import Path

from . import keystore

HEADER = ["time", "label", "frames", "seconds", "avg_ms", "worst_ms", "slow", "answering", "model"]
SLOW_MS = 33.3                      # a frame this long is two frames' worth at 60 fps (PERF_BUDGET.md section 1)
MAX_BYTES = 4 * 1024 * 1024         # about fifteen hours of play; then the file starts again
TARGET_FPS = 60.0
STEADY_SHARE = 0.02                 # start value: at most this share of seconds may hold a slow frame


def default_path() -> Path:
    return keystore.settings_dir() / "frames.csv"


def wanted(env=os.environ) -> bool:
    return str(env.get("NOCTURNE_FRAME_LOG", "")).strip().lower() in ("1", "on", "true", "yes")


def _clean(word, limit: int = 40) -> str:
    """A label or model name as it may go in the file: one short word, nothing that breaks a line or a cell."""
    return "".join(c for c in str(word or "") if c.isalnum() or c in "._:-")[:limit]


class FrameLog:
    def __init__(self, path: Path | None = None, on: bool | None = None, label: str | None = None, clock=time.time):
        self.path = Path(path) if path else default_path()
        self.on = wanted() if on is None else bool(on)
        self.label = _clean(label if label is not None else os.environ.get("NOCTURNE_FRAME_LABEL", ""))
        self.clock = clock
        self.lock = threading.Lock()

    def add(self, frames, seconds, worst, slow, answering: bool = False, model: str = "") -> bool:
        """One second of play, as the game counted it. Returns whether the log is on. Numbers that
        make no sense are dropped without a word: this must never be the thing that stops a game."""
        if not self.on:
            return False
        try:
            frames, slow = int(float(frames)), int(float(slow))
            seconds, worst = float(seconds), float(worst)
        except (TypeError, ValueError, OverflowError):
            return True
        if not (0 < frames <= 5000 and 0 < seconds <= 60 and 0 <= worst <= 60 and 0 <= slow <= frames):
            return True
        row = [time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.clock())), self.label, frames, f"{seconds:.3f}",
               f"{seconds / frames * 1000:.2f}", f"{worst * 1000:.1f}", slow, 1 if answering else 0, _clean(model)]
        try:
            with self.lock:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                fresh = not self.path.exists() or self.path.stat().st_size == 0 or self.path.stat().st_size > MAX_BYTES
                with open(self.path, "w" if fresh else "a", newline="", encoding="utf-8") as f:
                    out = csv.writer(f)
                    if fresh:
                        out.writerow(HEADER)
                    out.writerow(row)
        except OSError:
            pass
        return True


# ---------------------------------------------------------------------- reading it back
def read(path: Path) -> list:
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    rows.append({"label": r.get("label") or "", "model": r.get("model") or "",
                                 "frames": int(r["frames"]), "seconds": float(r["seconds"]),
                                 "worst_ms": float(r["worst_ms"]), "slow": int(r["slow"]),
                                 "answering": r.get("answering") == "1"})
                except (KeyError, TypeError, ValueError):
                    continue                # a line cut short by a closed game
    except OSError:
        pass
    return rows


def _nth(values: list, share: float) -> float:
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * share))] if values else 0.0


def summary(rows: list) -> list:
    """One entry per run and model, split by whether a suspect was answering."""
    groups: dict = {}
    for r in rows:
        groups.setdefault((r["label"], r["model"], r["answering"]), []).append(r)
    out = []
    for (label, model, answering), g in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        frames, seconds = sum(r["frames"] for r in g), sum(r["seconds"] for r in g)
        slow_seconds = sum(1 for r in g if r["slow"])
        out.append({"label": label, "model": model, "answering": answering, "seconds": len(g),
                    "fps": round(frames / seconds, 1) if seconds else 0.0,
                    "lowest_second_fps": round(min(r["frames"] / r["seconds"] for r in g), 1),
                    "worst_ms": round(max(r["worst_ms"] for r in g), 1),
                    "usual_worst_ms": round(_nth([r["worst_ms"] for r in g], 0.95), 1),
                    "slow_frames": sum(r["slow"] for r in g),
                    "slow_seconds_share": round(slow_seconds / len(g), 3)})
    return out


def verdicts(groups: list) -> list:
    """Per run and model: is the frame time steady while a suspect answers? (ok, sentence)"""
    out = []
    runs = sorted({(g["label"], g["model"]) for g in groups})
    for label, model in runs:
        name = " ".join(x for x in (label, model) if x) or "this run"
        mine = {g["answering"]: g for g in groups if (g["label"], g["model"]) == (label, model)}
        if True not in mine:
            out.append((None, f"{name}: no suspect answered during it, so there is nothing to compare."))
            continue
        a, idle = mine[True], mine.get(False)
        ok = a["fps"] >= TARGET_FPS * 0.95 and a["slow_seconds_share"] <= STEADY_SHARE
        said = (f"{name}: {a['fps']} fps while a suspect answers"
                + (f" against {idle['fps']} the rest of the time" if idle else "")
                + f"; a frame over {SLOW_MS:.0f} ms in {a['slow_seconds_share'] * 100:.0f} percent of those seconds"
                + (f" ({idle['slow_seconds_share'] * 100:.0f} percent the rest of the time)" if idle else "") + ".")
        out.append((ok, said))
    return out


def report_md(rows: list) -> str:
    if not rows:
        return ("No frames recorded. Start the game with NOCTURNE_FRAME_LOG=1 set, and with the frame-count graph in "
                "the game (tools/unreal/perf/apply_frames.ps1).")
    groups = summary(rows)
    out = ["# Frame record", "",
           "| Run | Model | Suspect answering | Seconds | Frames per second | Slowest second | Longest frame, ms | "
           "Longest frame in 19 seconds of 20, ms | Frames over 33 ms | Seconds with one |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for g in groups:
        out.append(f"| {g['label'] or '-'} | {g['model'] or '-'} | {'yes' if g['answering'] else 'no'} | {g['seconds']} | "
                   f"{g['fps']} | {g['lowest_second_fps']} | {g['worst_ms']} | {g['usual_worst_ms']} | {g['slow_frames']} | "
                   f"{g['slow_seconds_share'] * 100:.0f}% |")
    out += ["", f"Steady means: at least {TARGET_FPS * 0.95:.0f} frames per second while a suspect answers, and a frame over "
                f"{SLOW_MS:.0f} ms in no more than {STEADY_SHARE * 100:.0f} percent of those seconds.", ""]
    for ok, said in verdicts(groups):
        out.append(f"- {'STEADY' if ok else 'NOT STEADY' if ok is False else 'NO ANSWER'}: {said}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read Nocturne's frame record.")
    ap.add_argument("file", nargs="?", default=None, help="default: frames.csv beside the settings")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    rows = read(Path(args.file) if args.file else default_path())
    if args.json:
        print(json.dumps({"groups": summary(rows), "verdicts": verdicts(summary(rows))}, indent=1))
    else:
        print(report_md(rows))
    if not rows:
        return 2
    return 1 if any(ok is False for ok, _ in verdicts(summary(rows))) else 0


if __name__ == "__main__":
    sys.exit(main())
