"""The ear: an open microphone during an interview, turned into the detective's lines.

    ear = Ear(settings)
    ear.open()                      an interview began
    ear.poll(0, speaking=False)     -> what has happened since: hearing, heard, missed, silence
    ear.down(); ear.up()            the talk key, in "hold a key to speak"
    ear.close()                     the interview ended: the microphone is shut

Three ways of talking, chosen in Settings (tools/suspect_brain/settings.py, the Speaking tab):

    open    the microphone listens through the interview; a question ends at a short silence.
            On a headset the player may cut in while the suspect speaks. On speakers the
            microphone is deaf until the suspect has finished, or it would hear the game.
    hold    only what is said while the talk key is down counts.
    type    the microphone is never opened.

What it hands on for each question is the words and a small `heard` record in the form the
suspects' side reads (tools/suspect_brain/spoken.py): tone, whether it interrupted, how sure
the words are. The sound itself is dropped as soon as the words are out: nothing is
recorded, kept or sent anywhere.
"""
from __future__ import annotations

import secrets
import threading
import time
from collections import OrderedDict

from . import fix, mic as microphone, stt, tone, vad
from .stt.base import EarError

SILENCE_MS = 15000          # this long with nothing said after a suspect's answer is itself an answer
AFTER_SUSPECT_MS = 300      # on speakers: stay deaf this long after the suspect stops (the room rings)
SPEAKING_STALE_S = 3.0      # the game says "the suspect is speaking" with every poll; believed this long
ABANDONED_S = 6.0          # no question from the game for this long in an interview: the microphone is let go
CHECK_QUIET_FRAMES = 50     # the microphone check listens to the room for a second first
CHECK_SPEAK_MS = 12000
CHECK_LINE = "Good evening. I have a few questions."
KEEP_HEARD = 16

NOT_HERE = "the speech recogniser or its model is not in ear_models (run: python -m tools.suspect_ear.install)"   # console only
TYPED_LINE = "You can type your questions."     # all the player is told when speech is not set up on this PC

VERDICTS = {
    "good": "Clear. They will hear you.",
    "unclear": "Heard, but not word for word. Try once more, a little closer to the microphone.",
    "quiet": "Heard you, but faintly. Bring the microphone closer, or raise its level in Windows.",
    "loud": "Too loud: the sound is breaking up. Move the microphone a little away from your mouth.",
    "noisy": "The room is noisy. Holding a key to speak will work better here.",
    "silent": "Nothing was heard. Check that this is the right microphone and that it is not muted.",
    "shut": "The microphone could not be opened. You can type your questions instead.",
    "nomic": "No microphone was found on this PC. You can type your questions instead.",
    "noengine": "Speech is not set up on this PC yet. You can type your questions instead.",
}


PHASES = {      # what the check screen says while it runs
    "quiet": "Quiet for a moment. Listening to the room.",
    "speak": "Now say it.",
    "working": "…",
}
# The one line under the suspect's words that says what the microphone is doing.
LINES = {
    "off": "Type your question. Enter asks.",
    "idle": "Listening. Speak when you are ready, or click the line above to type.",
    "idle_hold": "Hold {key} and speak, or click the line above to type.",
    "idle_deaf": "…",
    "hearing": "Listening…",
    "working": "…",
}
HOW = {         # the check screen's three answers to "How are you listening?"
    "headset": {"listening_on": "headset", "talk_mode": "open"},
    "speakers": {"listening_on": "speakers", "talk_mode": "hold"},     # the surest way with the game's sound in the room
    "type": {"talk_mode": "type"},
}


def to_tone(cues: dict) -> str:
    """The five words the suspects' side reads."""
    if cues.get("loud") == "raised":
        return "shouting"
    if cues.get("pace") == "fast" or cues.get("cut_in"):
        return "pressing"
    if cues.get("loud") == "soft":
        return "quiet"
    if cues.get("halting") or cues.get("pace") == "slow":
        return "hesitant"
    return "calm"


def sureness(utt: vad.Utterance, words: int) -> float:
    """A rough 0..1 for "were those the words": the recogniser gives no score of its own, so this is
    the quality of the sound. A clear voice well above the room is near 1; a faint or broken one is low."""
    voiced = sorted(d for d, v in zip(utt.db, utt.voiced) if v)
    if not voiced:
        return 0.0
    above = voiced[len(voiced) // 2] - utt.floor_db
    sure = max(0.2, min(1.0, (above - 4.0) / 16.0))
    if utt.clipped > max(2, len(voiced) // 10):
        sure *= 0.6
    if words <= 1 and utt.voiced_ms > 2500:         # a lot of voice for one word: most of it was lost
        sure *= 0.6
    return round(sure, 2)


class Ear:
    def __init__(self, settings, recogniser=None, mic=None, devices=None, clock=time.monotonic, threaded: bool = True):
        self.settings = settings
        self.recogniser = recogniser
        self._mic_class = mic or microphone.Mic
        self._devices = devices or microphone.devices
        self.clock, self.threaded = clock, threaded
        self.lock = threading.RLock()
        self.mic = None
        self.seg = vad.Segmenter()
        self.mode = "type"              # how this interview is being held
        self.is_open = False
        self.working = 0                # questions whose words are being worked out
        self.events: list = []
        self.heard: OrderedDict = OrderedDict()
        self.problem = ""               # why speaking is not possible, in words for the player
        self.detail = ""                # the same for a developer: console only, never on screen
        self.engine = "unknown"         # unknown, loading, ready, missing
        self.baseline = tone.Baseline(settings.kept.get("voice_db"))
        self.early = None               # words being worked out during a pause: {"voiced", "done", "result"}
        self.speaking = (False, 0.0, None)      # the suspect is speaking, when we were told, characters voiced so far
        self.stopped_at = -1e9          # when the suspect was last known to stop speaking
        self.spoke_since = False        # the suspect has answered since the player last spoke
        self.quiet_frames = 0
        self.down_at = None
        self.check = None               # the microphone check, while it runs
        self.turn = 0                   # goes up when an interview opens or closes: late words are dropped
        self.early_running = None       # the last early job started, so a second never queues behind it

    # ------------------------------------------------------------------ what this PC can do
    def devices(self) -> list:
        found = self._devices()
        self.settings.set_mics([d["name"] for d in found if not d.get("default")])
        return found

    def _device_id(self, found: list):
        value = self.settings.values["mic"]
        if value == "default":
            return None
        others = [d for d in found if not d.get("default")]
        at = int(value) - 1
        return others[at]["id"] if at < len(others) else None

    def look(self) -> bool:
        """Can speaking work on this PC? A quick look that loads nothing, for the Settings screen: it must
        say "not set up" before the player has sat down with anyone. False once the recogniser is known
        to be missing; True while it is there, loading or not yet tried."""
        with self.lock:
            if self.engine == "unknown":
                if self.recogniser is None:
                    self.recogniser = stt.make()
                try:
                    there = self.recogniser.present()
                except Exception:
                    there = True                        # not known: the first interview will find out
                if not there:
                    self._missing(NOT_HERE)
            return self.engine != "missing"

    def warm(self) -> None:
        """Load the recogniser now, in the background, so the first question does not wait for it."""
        with self.lock:
            if self.engine != "unknown":
                return
            if not self.look():     # a quick look first, so the game knows at once and shows no headset card
                return
            self.engine = "loading"

        def load():
            try:
                self.recogniser.warm()
                self.engine = "ready"
            except EarError as e:
                self._missing(str(e))
            except Exception as e:
                self._missing(f"The speech recogniser failed to start: {type(e).__name__}")
        if self.threaded:
            threading.Thread(target=load, daemon=True).start()
        else:
            load()

    def _missing(self, detail: str) -> None:
        """Speaking cannot work on this PC. The player is told plainly and types; the reason, with the
        command that mends it, is for whoever reads the helper's console and never reaches the screen."""
        self.engine, self.problem, self.detail = "missing", TYPED_LINE, detail
        told = getattr(self.settings, "set_speaking", None)
        if told:                            # the Speaking tab then says so, and "Type" is what the game is told
            told(False)
        print(f"[ear] speaking is off: {detail}", flush=True)

    def way(self, found: list | None = None) -> str:
        """How questions can be put right now: the chosen way, or "type" when speaking cannot work."""
        chosen = self.settings.values["talk_mode"]
        if chosen == "type" or self.engine == "missing":
            return "type"
        return chosen if (found if found is not None else self.devices()) else "type"

    def status(self) -> dict:
        self.warm()
        found = self.devices()
        way = self.way(found)
        chosen = self.settings.values["talk_mode"]
        why = ""
        if chosen != "type" and way == "type":
            why = self.problem if self.engine == "missing" else VERDICTS["nomic"]
        device = self._device_id(found)
        name = next((d["name"] for d in found if d["id"] == device), "") if device is not None else \
            next((d["name"] for d in found if d.get("default")), found[0]["name"] if found else "")
        return {"way": way, "chosen": chosen, "engine": self.engine, "mic": name, "problem": why,
                "checked": bool(self.settings.kept.get("mic_checked")), "listening_on": self.settings.values["listening_on"],
                "key": self.settings.values["key_talk"], "open": self.is_open,
                "show_heard": self.settings.values["show_heard"] == "on"}

    # ------------------------------------------------------------------ an interview
    def _open_mic(self) -> bool:
        if self.mic is not None:
            return True
        found = self.devices()
        if not found:
            self.problem = VERDICTS["nomic"]
            return False
        try:
            self.mic = self._mic_class(self.on_frame, self._device_id(found))
            return True
        except EarError as e:
            self.problem = VERDICTS["shut"]         # the reason is for the console, not the screen
            print(f"[ear] {e}", flush=True)
            return False

    def _shut_mic(self) -> None:
        """Lets go of the microphone. Closing a real device waits for its own sound thread, and that
        thread waits for our lock in `on_frame`, so the close itself never happens under the lock
        nor on the sound thread: a short thread of its own does it."""
        mic, self.mic = self.mic, None
        if mic is None:
            return
        if self.threaded:
            threading.Thread(target=mic.close, daemon=True).start()
        else:
            mic.close()

    def open(self) -> dict:
        """An interview begins. Opens the microphone unless the player types."""
        self.warm()
        with self.lock:
            self.mode = self.way()
            self.seg = vad.Segmenter(end_ms=_patience(self.settings), floor_db=self.settings.kept.get("floor_db"))
            self.early, self.quiet_frames, self.spoke_since, self.down_at = None, 0, False, None
            self.speaking, self.stopped_at = (False, self.clock(), None), -1e9
            self.events.clear()         # the game counts from 0 again: nothing said to the last suspect is replayed
            self.turn += 1
            self.is_open = True
            if self.mode != "type" and not self._open_mic():
                self.mode = "type"
                self.events.append({"type": "problem", "title": "The microphone could not be opened", "message": self.problem})
            return self.status()

    def close(self) -> None:
        with self.lock:
            self.is_open = False
            self.turn += 1
            self.seg.reset()
            self.early = None
            if self.check is None:
                self._shut_mic()

    def down(self) -> None:
        with self.lock:
            if self.is_open and self.mode == "hold":
                self.seg.press()
                self.down_at = self._suspect_speaking()
                self.events.append({"type": "hearing", "cut": bool(self.down_at)})

    def up(self) -> None:
        with self.lock:
            if not (self.is_open and self.mode == "hold" and self.seg.holding):
                return
            before = self.seg.utt
            partial = bool(before and len(before.voiced) >= 3 and all(before.voiced[-3:]))     # let go mid-word
            kind, utt = self.seg.release()
            utt.cut_in = bool(self.down_at)
        if kind == "end":
            self._finish(utt, None, partial)

    # ------------------------------------------------------------------ the sound, 50 frames a second
    def _suspect_speaking(self) -> bool:
        said, when, _ = self.speaking
        return said and self.clock() - when < SPEAKING_STALE_S

    def on_frame(self, frame: bytes) -> None:
        finish = None
        with self.lock:
            if self.check is not None:
                return self._check_frame(frame)
            if not self.is_open or self.mode == "type":
                return
            if self.clock() - self.speaking[1] > ABANDONED_S:      # the game stopped asking: it is gone
                self.is_open = False
                self.turn += 1
                self.seg.reset()
                self.early = None
                self._shut_mic()
                return
            speaking = self._suspect_speaking()
            if self.mode == "hold":
                for kind, utt in self.seg.feed(frame) if self.seg.holding else self._idle(frame, learn=not speaking):
                    if kind == "end":                       # held past the longest question
                        utt.cut_in, finish = bool(self.down_at), (utt.trimmed(), None, True)
            else:
                deaf = self.settings.values["listening_on"] == "speakers" and (
                    speaking or self.clock() - self.stopped_at < AFTER_SUSPECT_MS / 1000)
                if deaf:
                    self.seg.reset()
                    self._idle(frame, learn=False)
                    return
                for kind, utt in self.seg.feed(frame):
                    if kind == "start":
                        utt.cut_in = speaking
                        self.quiet_frames = 0
                        self.events.append({"type": "hearing", "cut": speaking})
                    elif kind == "pause":
                        self._early(utt)
                    elif kind == "resume":
                        self.early = None
                    elif kind == "end":
                        finish = (utt, self.early, len(utt.db) * vad.FRAME_MS >= vad.MAX_MS)
                        self.early = None
                    elif kind == "drop":
                        self.early = None
                if finish is None and not self.seg.hearing:
                    self._count_silence(speaking)
        if finish is not None:
            self._finish(*finish)

    def _idle(self, frame: bytes, learn: bool) -> list:
        """A frame that is not part of a question: the meter still moves and the room is still learned."""
        db = self.seg.level = vad.level_db(frame)
        if learn and not self.seg._loud(db):
            self.seg._learn(db)
        return []

    def _count_silence(self, speaking: bool) -> None:
        """The player says nothing after an answer. Told once per answer; the suspects' side decides what it means."""
        if speaking:
            self.spoke_since, self.quiet_frames = True, 0
            return
        if not self.spoke_since or self.working:
            return
        self.quiet_frames += 1
        if self.quiet_frames * vad.FRAME_MS >= SILENCE_MS:
            self.spoke_since, self.quiet_frames = False, 0
            hid = self._keep({"source": "voice", "silence_ms": SILENCE_MS})
            self.events.append({"type": "silence", "id": hid, "ms": SILENCE_MS})

    # ------------------------------------------------------------------ from sound to words
    def _early(self, snapshot: vad.Utterance) -> None:
        """A short silence: work the words out now. If the player says no more, they are ready when the
        question is known to be over; if they go on, this is thrown away."""
        if self.early_running is not None and not self.early_running["done"].is_set():
            self.early = None           # one is still at work: the whole question is worked out at its end
            return
        job = {"voiced": sum(snapshot.voiced), "done": threading.Event(), "result": None}
        self.early = self.early_running = job

        def run():
            try:
                job["result"] = self.recogniser.hear(bytes(snapshot.trimmed().pcm))
            except Exception as e:
                job["result"] = e
            job["done"].set()
        if self.threaded:
            threading.Thread(target=run, daemon=True).start()
        else:
            run()

    def _finish(self, utt: vad.Utterance, early, partial: bool = False) -> None:
        with self.lock:
            self.working += 1
            self.spoke_since = False
            turn = self.turn

        def run():
            event = None
            try:
                if early is not None and early["voiced"] == sum(utt.voiced):
                    early["done"].wait(30)
                    got = early["result"]
                    if isinstance(got, Exception):
                        raise got
                else:
                    got = None
                if got is None:
                    got = self.recogniser.hear(bytes(utt.trimmed().pcm))
                event = self._heard(utt, got, partial)
            except EarError as e:
                if e.setup:
                    self._missing(str(e))
                event = {"type": "problem", "title": "Your words could not be made out", "message": "Say it again, or type it."}
            except Exception as e:
                print(f"[ear] failed: {type(e).__name__}", flush=True)      # the type only, never the words
                event = {"type": "problem", "title": "Your words could not be made out", "message": "Say it again, or type it."}
            finally:
                with self.lock:
                    self.working -= 1
                    if event and turn == self.turn:         # not if that interview has ended meanwhile
                        self.events.append(event)
        if self.threaded:
            threading.Thread(target=run, daemon=True).start()
        else:
            run()

    def _heard(self, utt: vad.Utterance, got, partial: bool) -> dict:
        text = fix.tidy(got.text, utt.voiced_ms)
        if not text:
            return {"type": "missed", "message": "Not heard clearly. Say it again, or type it."}
        with self.lock:
            cues = tone.measure(utt, text, self.baseline)
        record = {"source": "voice", "confidence": sureness(utt, cues["words"]), "partial": bool(partial),
                  "interrupted": bool(utt.cut_in)}
        if utt.cut_in and self.speaking[2] is not None:
            record["heard_chars"] = self.speaking[2]
        if self.settings.values["tone"] == "on":            # off: the words travel, the manner does not
            record.update(tone=to_tone(cues), **{k: cues[k] for k in ("loud", "pace", "halting", "voice_db", "wpm", "pauses", "longest_pause_ms")})
        hid = self._keep(record)
        return {"type": "heard", "id": hid, "text": text, "tone": record.get("tone", ""), "ms": round(got.ms)}

    def _keep(self, record: dict) -> str:
        hid = secrets.token_hex(4)
        with self.lock:
            self.heard[hid] = record
            while len(self.heard) > KEEP_HEARD:
                self.heard.popitem(last=False)
        return hid

    def take(self, hid) -> dict | None:
        """The `heard` record for a question, by the id the game sends with it."""
        with self.lock:
            record = self.heard.get(hid) if isinstance(hid, str) else None
            return dict(record) if record else None

    # ------------------------------------------------------------------ what the game asks
    def poll(self, since: int = 0, speaking: bool = False, said: int | None = None) -> dict:
        with self.lock:
            if self.speaking[0] and not speaking:
                self.stopped_at = self.clock()
            self.speaking = (bool(speaking), self.clock(), said if speaking else self.speaking[2])
            if speaking:
                self.spoke_since = True
            since = max(0, min(since, len(self.events)))
            state = ("off" if not self.is_open or self.mode == "type" else "working" if self.working
                     else "hearing" if self.seg.utt is not None else "idle")
            words = state
            if state == "idle" and self.mode == "hold":
                words = "idle_hold"
            elif state == "idle" and speaking and self.settings.values["listening_on"] == "speakers":
                words = "idle_deaf"
            return {"next": len(self.events), "state": state, "level": meter(self.seg.level), "events": self.events[since:],
                    "words": LINES[words].format(key=self.settings.values["key_talk"])}

    def setup(self, how: str) -> dict:
        """The check screen's first answer: a headset, speakers, or typing."""
        for key, value in HOW.get(how, {}).items():
            self.settings.choose(key, value)
        return self.status()

    # ------------------------------------------------------------------ the microphone check
    def check_start(self) -> dict:
        """Listen to the room for a second, then to one spoken line, and say how it went."""
        self.warm()
        with self.lock:
            self.check = {"phase": "quiet", "room": [], "seg": None, "verdict": "", "heard": "", "since": self.clock(),
                          "frames": 0}
            if self.engine == "missing":
                return self._check_done("noengine")
            if not self._open_mic():
                return self._check_done("nomic")
            return self.check_status()

    def _check_frame(self, frame: bytes) -> None:
        c = self.check
        c["frames"] += 1
        if c["phase"] == "quiet":
            c["room"].append(vad.level_db(frame))
            self.seg.level = c["room"][-1]
            if len(c["room"]) >= CHECK_QUIET_FRAMES:
                room = sorted(c["room"])[len(c["room"]) // 2]
                c.update(phase="speak", floor=room, seg=vad.Segmenter(end_ms=900, floor_db=max(-80.0, min(-30.0, room))), left=CHECK_SPEAK_MS)
        elif c["phase"] == "speak":
            c["left"] -= vad.FRAME_MS
            for kind, utt in c["seg"].feed(frame):
                if kind == "end":
                    c.update(phase="working", utt=utt)
                    self._check_judge(utt)
                    return
            self.seg.level = c["seg"].level
            if c["left"] <= 0:
                self._check_done("silent")

    def _check_judge(self, utt: vad.Utterance) -> None:
        mine = self.check               # a check cancelled or begun again meanwhile is not this one

        def run():
            try:
                got = self.recogniser.hear(bytes(utt.trimmed().pcm))
                text = fix.tidy(got.text, utt.voiced_ms)
            except Exception:
                with self.lock:
                    if self.check is mine:
                        self._check_done("noengine")
                return
            voiced = sorted(d for d, v in zip(utt.db, utt.voiced) if v)
            voice = voiced[len(voiced) // 2]
            want, have = set(fix_words(CHECK_LINE)), set(fix_words(text))
            with self.lock:
                c = self.check
                if c is not mine:
                    return
                c["heard"] = text
                if utt.clipped > max(2, len(voiced) // 10):
                    verdict = "loud"
                elif voice < -45.0:
                    verdict = "quiet"
                elif c["floor"] > -38.0 or voice - c["floor"] < 12.0:
                    verdict = "noisy"
                elif not text or len(want & have) < len(want) * 0.6:
                    verdict = "unclear" if text else "silent"
                else:
                    verdict = "good"
                if verdict in ("good", "noisy", "unclear"):         # usable: remember the room and the voice
                    self.baseline = tone.Baseline(voice)
                    self.settings.keep_fact(mic_checked=True, voice_db=float(round(voice, 1)), floor_db=float(round(c["floor"], 1)))
                self._check_done(verdict)
        if self.threaded:
            threading.Thread(target=run, daemon=True).start()
        else:
            run()

    def _check_done(self, verdict: str) -> dict:
        self.check.update(phase="done", verdict=verdict)
        out = self.check_status()
        self.last_check, self.check = self.check, None
        self.speaking = (self.speaking[0], self.clock(), self.speaking[2])     # the check is not a silence from the game
        if not self.is_open:
            self._shut_mic()
        return out

    def check_status(self) -> dict:
        with self.lock:
            c = self.check or getattr(self, "last_check", None)
            if c is None:
                return {"phase": "none", "level": 0, "verdict": "", "message": "", "heard": "", "usable": False}
            if c["phase"] == "quiet" and c["frames"] == 0 and self.clock() - c["since"] > 2.5:
                return self._check_done("silent")           # the device opened and gives no sound at all
            return {"phase": c["phase"], "level": meter(self.seg.level), "verdict": c["verdict"],
                    "message": VERDICTS.get(c["verdict"]) or PHASES.get(c["phase"], ""), "heard": c["heard"],
                    "usable": c["verdict"] in ("good", "noisy", "unclear")}

    def check_cancel(self) -> None:
        with self.lock:
            if self.check is not None:
                self.check = None
                if not self.is_open:
                    self._shut_mic()


def fix_words(text: str) -> list:
    import re
    return re.sub(r"[^a-z' ]+", " ", text.lower()).split()


def _patience(settings) -> int:
    from ..suspect_brain.settings import PATIENCE_MS
    return PATIENCE_MS[settings.values["mic_patience"]]


def meter(db: float) -> int:
    """0..100 for the level bar: -60 dB and below is empty, -10 dB is full."""
    return max(0, min(100, round((db + 60.0) * 2)))
