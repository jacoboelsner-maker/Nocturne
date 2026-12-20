"""A stand-in for the game: talk to a suspect in a terminal and hear the answer.

    python -m tools.suspect_voice.server --audio-dir %TEMP%\\nocturne_voice      (one window)
    python -m tools.suspect_voice.player lucia                                    (another)

It follows the same order as the Blueprint in docs/VOICE_PIPELINE.md section 6,
so it is the reference to port the timing from. It plays sound only: it has no
face to move, so steps 4 and 5 below are shown by `sample` and `Reader`, which the
tests drive, and by `--face`, which prints the jaw and blink values as a clip plays.

    1. POST /talk, play the beat's face at once.
    2. Ask /talk/poll for what is new until `done`.
    3. Play `say` clips in order of `seq`. A clip starts when it has arrived, the
       clip before it has ended plus `gap_ms`, and (for the first) `not_before_ms`
       has passed since the beat.
    4. While a clip plays, read its `mouth` letters by time (`sample`).
    5. Read the `face` letters by time always, and ask /face for more before they
       run out (`Reader`). A new `face` from a beat or tags replaces what is left.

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
    per-frame work: one frame of letters, each letter a number from 0 to 1.

    Before the start it is the first frame, and past the end it is the last one
    held. It is never zero: on a signed curve (gaze, head) zero is hard to one
    side, so a face read past its end would snap its eyes away."""
    frames = len(curves) // channels
    if frames == 0:
        return []
    frame = max(0, min(frames - 1, int(seconds * fps)))
    return [(ord(c) - 65) / LEVELS for c in curves[frame * channels:(frame + 1) * channels]]


class Reader:
    """The face track as the game keeps it: one string, read by the clock, topped up
    from /face before it runs out. `fetch(ms)` returns a face chunk
    ({"curves", "frames", "fps"}); `clock()` returns seconds."""

    AHEAD = 0.5                     # ask for more when less than this many seconds are left

    def __init__(self, fetch, channels: int, fps: int, clock=time.perf_counter):
        self.fetch, self.channels, self.fps, self.clock = fetch, channels, fps, clock
        self.curves, self.t0 = "", clock()

    def replace(self, chunk: dict) -> None:
        """A beat or tags event: its face starts now and what was queued is dropped."""
        self.curves, self.t0 = chunk["curves"], self.clock()

    def _left(self) -> float:
        return len(self.curves) / self.channels / self.fps - (self.clock() - self.t0)

    def values(self) -> list[float]:
        if self._left() < self.AHEAD:
            played = max(0, min(len(self.curves) // self.channels, int((self.clock() - self.t0) * self.fps)))
            if self._left() <= 0:               # ran dry: start afresh from now
                self.curves, self.t0 = "", self.clock()
            else:                               # drop what has played, keep the clock on the rest
                self.curves = self.curves[played * self.channels:]
                self.t0 += played / self.fps
            self.curves += self.fetch(2000)["curves"]
        return sample(self.curves, self.channels, self.fps, self.clock() - self.t0)


FACE_NAMES: list = []


def face_index(name: str) -> int:
    return next((i for i, n in enumerate(FACE_NAMES) if n.startswith(name)), 0)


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


def play(client: Client, suspect: str, text: str, out=sys.stdout, face: Reader | None = None,
         mouth_channels: int = 10, fps: int = 30) -> dict:
    t0 = time.perf_counter()
    play_end, pause, first_heard, done = 0.0, 0.0, None, {}

    def now() -> float:
        return (time.perf_counter() - t0) * 1000

    for _, event in client.talk(suspect, text):
        kind = event["type"]
        if kind == "beat":
            pause = event["pause_ms"]
            if face:
                face.replace(event["face"])
            print(f"  ({event['register']}: {event['emotion']}, {event['gesture']}"
                  + (", the tell" if event["tell"] else "") + ")", file=out)
        elif kind == "say":
            start = max(play_end + event["gap_ms"], event["not_before_ms"] if event["seq"] == 0 else 0.0)
            if now() < start:
                time.sleep((start - now()) / 1000)
            began = now()
            first_heard = began if first_heard is None else first_heard
            print(f"  [{began:5.0f} ms] {event['text']}", file=out, flush=True)
            if face:                            # what the game would set on the face at the clip's middle
                jaw = sample(event["mouth"], mouth_channels, fps, event["ms"] / 2000)[0]
                print(f"           jaw {jaw:.2f}  blink {face.values()[face_index('eyeBlink')]:.2f}", file=out)
            if event["audio"] and winsound:
                winsound.PlaySound(client.call(event["url"], raw=True), winsound.SND_MEMORY)   # returns when it ends
            else:
                time.sleep(event["ms"] / 1000 if winsound else 0)
            play_end = now() if winsound else began + event["ms"]
        elif kind == "tags" and face and event.get("face"):
            face.replace(event["face"])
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
    ap.add_argument("--face", action="store_true", help="also print the jaw and blink values the game would set")
    args = ap.parse_args()
    client = Client(args.url)
    status = client.call("/voice")
    FACE_NAMES[:] = status["channels"]["face"]
    face = Reader(lambda ms: client.call(f"/face?game={client.game}&suspect={args.suspect}&ms={ms}"),
                  len(FACE_NAMES), status["fps"]) if args.face else None
    print(f"Voice: {status['voice']}" + ("" if status["ready"] else f" (not ready: {status['problem']})")
          + ("" if winsound else "  [no sound on this system: timings only]"))
    while True:
        try:
            line = input("Detective> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if line:
            play(client, args.suspect, line, face=face, mouth_channels=len(status["channels"]["mouth"]),
                 fps=status["fps"])


if __name__ == "__main__":
    main()
