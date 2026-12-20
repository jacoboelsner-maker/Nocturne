"""One turn of an interview, from the detective's line to sound and a moving face.

    pipeline = VoicePipeline(Engine(provider), tts.make("kokoro"))
    for event in pipeline.turn("lucia", "Where were you at a quarter to eleven?"):
        ...

It wraps the conversation engine (tools/suspect_brain) and passes its events on,
with three changes:

    beat   gains `face`: the suspect's first reaction, ready before the model has
           answered. A flinch when caught, the tell, the look.
    speech becomes `say`: the sentence with its audio and its lip sync.
    tags   gains `face` when the model chose a different emotion or gesture.

The wait is kept short four ways. The reaction plays at once. The model's reply
is spoken a sentence at a time, as each one is checked. The opening sentence is
cut at its first breath, and that first piece is made into sound while the model
is still writing the rest (it is thrown away if the guard changes the sentence).
And while one sentence plays, the next is already being made.

How the game plays `say` events, in order of `seq`:
    start a clip when it has arrived, AND the one before has ended plus `gap_ms`,
    AND (for the first) `not_before_ms` has passed since the beat.
`at_ms` is when that rule would start the clip, worked out here for the latency
reports; the game does not need it.
"""
from __future__ import annotations

import os
import queue
import secrets
import threading
import time
from collections import OrderedDict
from typing import Iterator

from . import casting, text as words, visemes
from . import body as bodies
from .body import Body
from .face import FACE, Face, flinch_for
from .tts.base import Clip, VoiceError

FACE_CHUNK = 2.0            # seconds of face sent at a time
EARLY_WAIT = 20.0           # longest wait for an early clip before making the piece afresh
READING_WPM = 160.0         # how long a line is shown when there is no audio for it


class AudioStore:
    """Finished clips, by id. Kept in memory for the local server, and written as
    .wav files when a folder is given (Unreal's media player opens files)."""

    cleared: set = set()                # folders already emptied by this program

    def __init__(self, folder: str | None = None, keep: int = 60):
        self.folder, self.keep = folder, keep
        self.clips: OrderedDict = OrderedDict()
        self.lock = threading.Lock()
        if folder:
            os.makedirs(folder, exist_ok=True)
        if folder and os.path.abspath(folder) not in AudioStore.cleared:
            AudioStore.cleared.add(os.path.abspath(folder))
            for name in os.listdir(folder):             # last session's leftovers, once
                if name.endswith(".wav"):
                    self._remove(os.path.join(folder, name))

    @staticmethod
    def _remove(path: str) -> None:
        try:
            os.remove(path)
        except OSError:
            pass                                        # still open in the game: next time

    def put(self, clip_id: str, wav: bytes) -> str | None:
        with self.lock:
            self.clips[clip_id] = wav
            while len(self.clips) > self.keep:
                old, _ = self.clips.popitem(last=False)
                if self.folder:
                    self._remove(os.path.join(self.folder, old + ".wav"))
        if not self.folder:
            return None
        path = os.path.join(self.folder, clip_id + ".wav")
        try:
            with open(path + ".part", "wb") as f:
                f.write(wav)
            os.replace(path + ".part", path)            # the game never sees half a file
        except OSError:                                 # disk full, folder gone: the clip is still at its url
            return None
        return path

    def get(self, clip_id: str) -> bytes | None:
        with self.lock:
            return self.clips.get(clip_id)


class _Listening:
    """Sits between the engine and its model so the pipeline can read the reply as
    it is written. It changes nothing the engine sees."""

    def __init__(self, inner):
        self.inner, self.watchers = inner, {}

    def stream(self, request):
        watch = self.watchers.get(threading.get_ident())
        for chunk in self.inner.stream(request):
            if watch:
                watch(chunk)
            yield chunk

    def __getattr__(self, name):
        return getattr(self.inner, name)


class VoicePipeline:
    def __init__(self, engine, voice, seed: int = 0, audio_dir: str | None = None, split_first: bool = True):
        self.engine, self.voice = engine, voice
        self.split_first = split_first  # cut the opening sentence at its first breath (off only to measure the gain)
        self.faces = {s: Face(s, seed) for s in casting.CASTING}
        self.bodies = {s: Body(s, seed) for s in casting.CASTING}       # under the same lock as the faces
        self.face_lock = threading.RLock()
        self.shown: dict = {}           # suspect -> (clock, the body's own time the game had reached then)
        self.clock = time.perf_counter
        self.audio = AudioStore(audio_dir)
        self.voice_down = None          # a setup problem with the voice, reported once
        # Make the opening piece while the model is still writing. Off for now: in the committed
        # run the audio was ready 0.27 s sooner at the median with it, in three earlier runs between
        # nothing and 0.11 s (tests/voice/reports/kokoro/report.md), and on an opening
        # of under four words its guess disagrees with the guard, so the work is thrown away.
        # Measure on the game's PC before turning it on. Never used with a voice that is
        # not on this PC, because the early piece has not passed the guard yet.
        self.early = False
        self.ms_per_word = 85.0         # how long this machine takes to make a word of speech; it learns
        if not isinstance(engine.provider, _Listening):
            engine.provider = _Listening(engine.provider)

    # ------------------------------------------------------------------ face
    def _face(self, suspect: str, seconds: float = FACE_CHUNK, flush: bool = False, **react) -> dict:
        with self.face_lock:
            face = self.faces[suspect]
            if react:
                face.react(**react)
            track = face.chunk(seconds)
        return {"suspect": suspect, "fps": track.fps, "ms": round(track.seconds * 1000),
                "flush": flush, "curves": track.encode()}

    def _body(self, suspect: str, seconds: float = FACE_CHUNK, flush: bool = False, talk: tuple | None = None, **react) -> dict:
        """The next stretch of body. The track is made ahead of what the game has shown, so a track
        that replaces the old one (`flush`) first takes the body back to the moment the game has
        reached, by the clock: the new track then starts where the hands are on screen.
        `talk`: (seconds, stressed moments, seconds from now until the clip starts)."""
        with self.face_lock:
            body, now = self.bodies[suspect], self.clock()
            wall, reached = self.shown.get(suspect, (now, body.t))
            reached = min(body.t, reached + now - wall)
            if flush:
                body.rewind(reached)
            if talk:
                body.speaking(talk[0], talk[1], at=body.t + max(0.0, talk[2]))
            if react:
                body.react(**react)
            self.shown[suspect] = (now, body.t if flush else reached)
            track = body.chunk(seconds)
        return {"suspect": suspect, "fps": track.fps, "ms": round(track.seconds * 1000),
                "flush": flush, "count": len(track.channels), "curves": bodies.encode(track)}

    @staticmethod
    def _stresses(say: dict) -> list:
        return bodies.accents(visemes.decode(say.get("mouth") or "", visemes.MOUTH, say.get("fps") or visemes.FPS))

    def idle(self, suspect: str, seconds: float = FACE_CHUNK, body: bool = False, attend: bool | None = None) -> dict:
        """The next stretch of face, and of body if asked. The game asks for more before it runs out.
        `attend`: the detective has sat down in front of this suspect (True) or walked away (False)."""
        with self.face_lock:                    # one hold for both, so a beat cannot land between them
            if attend is not None:
                self.bodies[suspect].attend(attend)
            out = {"type": "face", **self._face(suspect, seconds)}
            if body:
                out["body"] = self._body(suspect, seconds)
        return out

    def idle_body(self, suspect: str, seconds: float = FACE_CHUNK, attend: bool | None = None) -> dict:
        """The next stretch of body alone."""
        with self.face_lock:
            if attend is not None:
                self.bodies[suspect].attend(attend)
            return {"type": "body", **self._body(suspect, seconds)}

    # ----------------------------------------------------------------- voice
    def _clip(self, text: str, suspect: str, register: str) -> tuple[Clip | None, str | None]:
        """Make the audio for one piece. A voice that fails never stops the interview."""
        if self.voice_down is not None:
            return None, self.voice_down
        try:
            return self.voice.say(text, suspect, register), None
        except VoiceError as e:
            if e.setup:
                self.voice_down = str(e)
            return None, str(e)
        except Exception as e:                          # the game must never hang on the voice
            return None, f"{type(e).__name__}: {e}"

    def _say(self, turn_id: str, seq: int, text: str, suspect: str, register: str,
             made: tuple | None = None) -> tuple[dict, Clip | None]:
        """One `say` event. With no audio the line is still sent, and the game shows
        it as a subtitle for about as long as it takes to read."""
        s = casting.settings(suspect, register)
        event = {"type": "say", "seq": seq, "suspect": suspect, "text": text, "register": register,
                 "audio": None, "url": None, "file": None, "fps": visemes.FPS, "mouth": "", "rough": False}
        clip, error = made or self._clip(text, suspect, register)
        if clip is None:
            event.update(ms=round(words.word_count(text) / READING_WPM * 60000) + 400, voice_error=error)
            return event, None
        if clip.phones and not clip.rough:
            keys = visemes.keys_from_ipa(clip.phones)
        elif clip.phones:                               # a stand-in voice with its own rough timings
            keys = []
            for p, a, b in clip.phones:
                shape = visemes.ROUGH.get(p.lstrip("'"), "sil")
                weight = (visemes.STRESS["ˈ"] if p.startswith("'") else visemes.UNSTRESSED) if shape in visemes.VOWELS else 1.0
                if p != "_":
                    keys.append(visemes.Key(a, b, shape, weight))
        else:                                           # a voice that reports nothing: estimate from the text
            lead_in, lead_out = visemes.silence_edges(clip.pcm, clip.rate)
            keys = visemes.keys_from_rough(words.rough_phones(words.spoken(text)), clip.seconds, lead_in, lead_out)
        track = visemes.track(keys, clip.seconds, mouth=s["mouth"])
        clip_id = f"{turn_id}-{seq}"
        path = self.audio.put(clip_id, clip.wav())
        event.update(audio=clip_id, url=f"/audio/{clip_id}.wav", file=path, ms=round(clip.seconds * 1000),
                     mouth=track.encode(), rough=clip.rough or not clip.phones, synth_ms=round(clip.synth_ms))
        return event, clip

    def speak(self, suspect: str, text: str, register: str = "calm") -> list[dict]:
        """A written line with no model behind it (a greeting, one of the written ambient lines).
        Never for a model's words: nothing here is checked by the guard."""
        turn_id, out, gap = secrets.token_hex(4), [], casting.settings(suspect, register)["gap_ms"]
        from ..suspect_brain.guard import sentences as split_sentences
        for seq, sentence in enumerate(split_sentences(text)):
            event, clip = self._say(turn_id, seq, sentence, suspect, register)
            event.update(gap_ms=0 if seq == 0 else gap, not_before_ms=0)
            if clip:
                with self.face_lock:            # a written line: no clock to go by, so the body follows on from what it knows
                    self.faces[suspect].speaking(clip.seconds)
                    self.bodies[suspect].speaking(clip.seconds, self._stresses(event))
            out.append(event)
        return out

    # ------------------------------------------------------------------ turn
    def turn(self, suspect: str, text: str, present=(), turn_id: str | None = None, heard=None) -> Iterator[dict]:
        t0 = time.perf_counter()
        turn_id = turn_id or secrets.token_hex(4)
        work: queue.Queue = queue.Queue()       # engine events, in order
        out: queue.Queue = queue.Queue()        # game events, in order
        stats = {"clips": 0, "speech_ms": 0, "synth_ms": 0, "stall_ms": 0, "first_audio_ms": None,
                 "first_audible_ms": None, "voice_errors": 0, "early": False}

        early = {"text": None, "made": None, "ready": threading.Event(), "register": "calm", "so_far": ""}

        def ms() -> float:
            return (time.perf_counter() - t0) * 1000

        def overhear(chunk: str) -> None:       # the model's reply, as it is written
            if early["text"] is not None or not self.early or not getattr(self.voice, "local", False):
                return
            early["so_far"] += chunk
            head = words.opening(early["so_far"])
            if head:
                early["text"] = head

                def make():
                    early["made"] = self._clip(head, suspect, early["register"])
                    early["ready"].set()
                threading.Thread(target=make, daemon=True).start()

        def listen():                           # the engine, the model and the guard
            self.engine.provider.watchers[threading.get_ident()] = overhear
            try:
                with self.engine.busy:          # one change at a time in a night (tools/suspect_brain/server.py, game)
                    for event in self.engine.turn(suspect, text, present, **({"heard": heard} if heard is not None else {})):
                        if event["type"] == "beat":
                            early["register"] = event["register"]
                        work.put(event)
            except Exception as e:              # should not happen: the engine catches its own trouble
                work.put({"type": "done", "error": f"{type(e).__name__}: {e}", "void": False})
            finally:
                self.engine.provider.watchers.pop(threading.get_ident(), None)
            work.put(None)

        def voice():                            # the voice and the face
            try:
                speak()
            except Exception as e:
                # A fault here must not hang the game or lose what the engine learned: pass the
                # rest of the engine's events on as they are, with speech as subtitles only.
                fault, seq = f"voice pipeline: {type(e).__name__}: {e}", 1000
                while True:
                    event = work.get()
                    if event is None:
                        break
                    if event["type"] == "speech":
                        event = {"type": "say", "seq": seq, "suspect": suspect, "text": event["text"], "audio": None,
                                 "url": None, "file": None, "mouth": "", "fps": visemes.FPS, "rough": False, "gap_ms": 0,
                                 "not_before_ms": 0, "ms": round(words.word_count(event["text"]) / READING_WPM * 60000) + 400,
                                 "voice_error": fault}
                        seq += 1
                    elif event["type"] == "done":
                        event = {**event, **stats, "turn": turn_id, "voice": self.voice.name,
                                 "voice_down": self.voice_down, "fault": fault}
                    out.put(event)
                out.put(None)

        def speak():
            cue = {"register": "calm", "emotion": "calm", "gesture": None, "pause_ms": 0}
            seq, play_end, first = 0, 0.0, True
            while True:
                event = work.get()
                if event is None:
                    out.put(None)
                    return
                kind = event["type"]
                if kind == "beat":
                    cue = event
                    event = {**event, "turn": turn_id,
                             "face": self._face(suspect, flush=True, register=cue["register"], emotion=cue["emotion"],
                                                gesture=cue["gesture"], flinch=flinch_for(cue)),
                             "body": self._body(suspect, flush=True, register=cue["register"], emotion=cue["emotion"],
                                                gesture=cue["gesture"], flinch=flinch_for(cue))}
                elif kind == "speech":
                    gap = casting.settings(suspect, cue["register"])["gap_ms"]
                    pieces = words.chunks(event["text"], first=first and self.split_first)
                    i = 0
                    while pieces:
                        piece, made = pieces.pop(0), None
                        if seq == 0 and early["text"] == piece and early["ready"].wait(EARLY_WAIT):
                            made, stats["early"] = early["made"], True      # it was already being made
                        elif seq and self.split_first:
                            # Will this take longer to make than the audio still waiting to be played?
                            # Then make only as far as the next comma, and keep the speech flowing.
                            waiting = play_end - ms()
                            if words.word_count(piece) * self.ms_per_word > waiting + gap:
                                piece, *rest = words.breaths(piece)
                                pieces = rest + pieces
                        say, clip = self._say(turn_id, seq, piece, suspect, cue["register"], made)
                        ready = ms()
                        say["gap_ms"] = 0 if seq == 0 else (60 if i else gap)
                        say["not_before_ms"] = cue["pause_ms"] if seq == 0 else 0
                        at = max(ready, play_end + say["gap_ms"], say["not_before_ms"])
                        if seq and ready > play_end + say["gap_ms"]:
                            stats["stall_ms"] += round(ready - play_end - say["gap_ms"])
                        say.update(ready_ms=round(ready), at_ms=round(at))
                        play_end = at + say["ms"]
                        if clip:
                            stats["clips"] += 1
                            stats["speech_ms"] += say["ms"]
                            stats["synth_ms"] += say["synth_ms"]
                            n = max(1, words.word_count(piece))     # learn how fast this machine makes speech
                            self.ms_per_word += (clip.synth_ms / n - self.ms_per_word) * 0.2
                            if stats["first_audio_ms"] is None:
                                stats["first_audio_ms"], stats["first_audible_ms"] = round(ready), round(at)
                            with self.face_lock:
                                self.faces[suspect].speaking(clip.seconds + gap / 1000)
                            # The body is told when this clip will be heard, and its track is made again from
                            # the moment the game has reached: the stressed words then fall where they are spoken.
                            say["body"] = self._body(suspect, flush=True, talk=(clip.seconds + gap / 1000, self._stresses(say),
                                                                                  (at - ms()) / 1000))
                        else:
                            stats["voice_errors"] += 1
                        out.put(say)
                        seq += 1
                        i += 1
                        first = False
                    continue
                elif kind == "tags":
                    if (event.get("emotion"), event.get("gesture")) != (cue.get("emotion"), cue.get("gesture")):
                        event = {**event, "face": self._face(suspect, flush=True, emotion=event.get("emotion"),
                                                             gesture=event.get("gesture")),
                                 # The model's choice reaches the body only if it is new and an everyday gesture:
                                 # never a tell, an admission's gesture or one that changes a prop (body.from_tags).
                                 "body": self._body(suspect, flush=True, emotion=event.get("emotion"),
                                                    gesture=event.get("gesture") if event.get("gesture") != cue.get("gesture")
                                                    and bodies.from_tags(suspect, event.get("gesture")) else None)}
                elif kind == "done":
                    event = {**event, **stats, "turn": turn_id, "voice": self.voice.name,
                             "voice_down": self.voice_down, "play_end_ms": round(play_end)}
                out.put(event)

        threading.Thread(target=listen, daemon=True).start()
        threading.Thread(target=voice, daemon=True).start()
        while True:
            event = out.get()
            if event is None:
                return
            yield event


CHANNELS = {"mouth": visemes.MOUTH, "face": FACE, "body": {s: bodies.channels(s) for s in bodies.ANCHORS}}
