"""A stand-in for the game: talk to a suspect in a terminal and hear the answer.

    python -m tools.suspect_voice.server --audio-dir %TEMP%\\nocturne_voice      (one window)
    python -m tools.suspect_voice.player lucia                                    (another)

It does exactly what the Blueprint in docs/VOICE_PIPELINE.md section 6 does, in
the same order, so it is also the reference to port from:

    1. POST /talk, play the beat's face at once.
    2. Ask /talk/poll for what is new until `done`.
    3. Play `say` clips in order of `seq`. A clip starts when it has arrived, the
       clip before it has ended plus `gap_ms`, and (for the first) `not_before_ms`
       has passed since the beat.
    4. While a clip plays, read its `mouth` letters by time; read the `face`
       letters by time always, and ask /face for more before they run out.

Sound is played with Windows' own player (winsound); on other systems the lines
are printed with their timings and no sound.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request

from .visemes import LEVELS

try:
    import winsound
except ImportError:
    winsound = None


def sample(curves: str, channels: int, fps: int, seconds: float) -> list[float]:
    """The values of every curve at a moment. This is the whole of the Blueprint's
    per-frame work: one frame of letters, each letter a number from 0 to 1."""
    frame = int(seconds * fps)
    if frame < 0 or (frame + 1) * channels > len(curves):
        return [0.0] * channels
    return [(ord(c) - 65) / LEVELS for c in curves[frame * channels:(frame + 1) * channels]]


class Client:
    def __init__(self, base: str = "http://127.0.0.1:8765", game: str = "player"):
        self.base, self.game = base, game

    def call(self, path: str, body: dict | None = None, raw: bool = False):
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode())
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        return data if raw else json.loads(data)

    def talk(self, suspect: str, text: str):
        """Yield each event with the time it arrived, in ms since the question."""
        t0 = time.perf_counter()
        got = self.call("/talk", {"game": self.game, "suspect": suspect, "text": text})
        while True:
            for event in got["events"]:
                yield (time.perf_counter() - t0) * 1000, event
            if got["done"]:
                return
            got = self.call(f"/talk/poll?turn={got['turn']}&since={got['next']}&wait=300")


def play(client: Client, suspect: str, text: str, out=sys.stdout) -> dict:
    t0 = time.perf_counter()
    play_end, pause, first_heard, done = 0.0, 0.0, None, {}

    def now() -> float:
        return (time.perf_counter() - t0) * 1000

    for _, event in client.talk(suspect, text):
        kind = event["type"]
        if kind == "beat":
            pause = event["pause_ms"]
            print(f"  ({event['register']}: {event['emotion']}, {event['gesture']}"
                  + (", the tell" if event["tell"] else "") + ")", file=out)
        elif kind == "say":
            start = max(play_end + event["gap_ms"], event["not_before_ms"] if event["seq"] == 0 else 0.0)
            if now() < start:
                time.sleep((start - now()) / 1000)
            began = now()
            first_heard = began if first_heard is None else first_heard
            print(f"  [{began:5.0f} ms] {event['text']}", file=out, flush=True)
            if event["audio"] and winsound:
                winsound.PlaySound(client.call(event["url"], raw=True), winsound.SND_MEMORY)   # returns when it ends
            else:
                time.sleep(event["ms"] / 1000 if winsound else 0)
            play_end = now() if winsound else began + event["ms"]
        elif kind == "notebook":
            print(f"  + notebook: {event['title']}", file=out)
        elif kind == "reveal":
            print(f"  + opened: {event['id']}", file=out)
        elif kind == "problem":
            print(f"  ! {event['title']}: {event['message']}", file=out)
        elif kind == "done":
            done = event
    print(f"  first word heard after {first_heard or 0:.0f} ms (written pause {pause} ms); "
          f"audio was ready at {done.get('first_audio_ms')} ms", file=out)
    return done


def main():
    ap = argparse.ArgumentParser(description="Talk to a suspect and hear the answer.")
    ap.add_argument("suspect", choices=["lucia", "nico", "enzo"])
    ap.add_argument("--url", default="http://127.0.0.1:8765")
    args = ap.parse_args()
    client = Client(args.url)
    status = client.call("/voice")
    print(f"Voice: {status['voice']}" + ("" if status["ready"] else f" (not ready: {status['problem']})")
          + ("" if winsound else "  [no sound on this system: timings only]"))
    while True:
        try:
            line = input("Detective> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if line:
            play(client, args.suspect, line)


if __name__ == "__main__":
    main()
