"""The free way to play: a model on the player's own PC, served by Ollama.
No key, no account, no cost, no internet once the model is downloaded. This is
what answers when no key is saved (`--provider player`), and `--provider local`.

Standard library only. Ollama's own chat format (`POST /api/chat`), not its
OpenAI-style one, for three reasons measured on the PC on 2026-12-20 with
Ollama 0.40.25 and gemma4:12b:

- The model thinks before it answers unless told not to, and on the OpenAI-style
  address the thinking arrived and the answer was empty. Here `think: false`
  switches it off: a suspect's line is short and the rules have already decided
  what may be said.
- Ollama gives a model 4,096 tokens of memory by default and cuts what does not
  fit without saying so. A suspect's prompt is about 3,000 before anyone has
  spoken. `num_ctx` asks for 8,192.
- The first call loads the model, which took two and a half minutes on the PC
  while the game was also starting. So the model is loaded ahead (`warm`, with
  a long limit, when the helper starts), kept loaded between questions
  (`keep_alive`), and a question that arrives before it is ready is handed back
  at once with a "getting ready" card instead of hanging.

    NOCTURNE_OLLAMA_URL     default http://127.0.0.1:11434
    NOCTURNE_OLLAMA_MODEL   default: chosen for this PC by the room its card has beside the game (`choose`)
    NOCTURNE_OLLAMA_GPU_LAYERS, NOCTURNE_OLLAMA_BATCH   off; ways to lean less on the card (see __init__)
    NOCTURNE_OLLAMA_CTX     default 8192

What it does for a small model, beyond the above:
- The closing reminder from prompt.py goes at the very end of what the model
  reads, where a small model weighs it most.
- Stop sequences cut a model that starts writing the detective's next line or
  a stage direction of its own.
- `tidy` removes the habits small models have that are not speech: a name
  label in front ("Lucia:"), the whole reply in quotation marks, an opening
  stage direction in brackets.
- The accusation judge is asked for JSON by Ollama's own switch.
None of this replaces the guard: every sentence is still checked by the rules
before it is spoken, and a locked secret is still not in the prompt at all.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.request

from ._chat_http import _OPENER, check_address
from .errors import ProviderError
from .openai_compat import STOP, chat_messages

DEFAULT_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "gemma4:12b"        # 8 GB to download
# The models the game knows how to use, best first: the download size, and `vram_gb`, the
# graphics memory the model holds once loaded with the game's 8,192 tokens of memory.
# Only gemma4:12b's is measured (9,074 MiB on the PC, 2026-12-20); the other two are the
# download plus the same overhead, and wait for a measurement. All three are the 4-bit
# builds, which is what Ollama's plain tags are: there is no smaller build of the same model.
# Which one a PC gets is decided by the room the card has beside the game (vram.py).
MODELS = (
    {"id": "gemma4:12b", "download_gb": 8.0, "vram_gb": 8.9},
    {"id": "gemma4:e4b", "download_gb": 6.6, "vram_gb": 7.4},      # start value
    {"id": "gemma4:e2b", "download_gb": 4.6, "vram_gb": 5.4},      # start value. The small one
)
LEAST_CARD_GB = 8                   # below this the honest advice is a key
ROOM_KEPT_S = 30.0                  # how long one look at what the card holds is trusted
NUM_CTX = 8192
KEEP_ALIVE_S = 30 * 60              # how long Ollama keeps the model loaded after each question
CHARS_PER_TOKEN = 3.2               # a cautious count for English with names and Italian in it (4 is usual)
LOAD_TIMEOUT = 600.0                # the first load, with the game starting beside it
SERVICE = "The AI on this PC"

_LABEL = re.compile(r"^\s*(?:\*\*)?[A-Z][\w'’]*(?: [A-Z][\w'’]*)?(?:\*\*)?\s*:\s*(?:\*\*)?\s*")
_ASIDE = re.compile(r"^\s*\([^)]{0,200}\)\s*")
_QUOTES = "\"“”"
HEAD = 48                           # characters held back to see how the reply opens


def tidy(chunks, names=()):
    """Pass a model's reply through, without the wrapping a small model puts round it.
    Only the opening is held back, so the first sentence is not delayed. `names`: the
    suspect's name, so that "Lucia:" is taken for a label and "Listen: ..." is not."""
    head, opened, quoted = "", False, False
    names = tuple(n.lower() for n in names if n)
    for chunk in chunks:
        if not opened:
            head += chunk
            start = head.lstrip()
            if start.startswith("(") and ")" not in start and len(start) < 200:
                continue                            # an opening stage direction, not closed yet
            if len(head) < HEAD and not re.search(r"[.!?…]\s", _ASIDE.sub("", start)):
                continue
            chunk, opened, quoted = _open(head, names)
        if quoted:
            chunk = chunk.translate({ord(c): None for c in _QUOTES})
        if chunk:
            yield chunk
    if not opened and head:
        chunk, _, quoted = _open(head, names)
        if quoted:
            chunk = chunk.translate({ord(c): None for c in _QUOTES})
        if chunk:
            yield chunk


def _open(head: str, names: tuple):
    head = head.lstrip()
    for _ in range(2):                              # "(She sighs.) Lucia: ..." in either order
        head = _ASIDE.sub("", head, count=1)
        m = _LABEL.match(head)
        if m and any(n in re.findall(r"[a-z]+", m.group(0).lower()) for n in names):
            head = head[m.end():]
    quoted = head.startswith(tuple(_QUOTES))
    return head, True, quoted


def _full(name: str) -> str:
    return name if ":" in name else name + ":latest"


def _known(name: str) -> dict:
    """The entry of MODELS for a model's name, or {} for one the game does not know."""
    return next((m for m in MODELS if _full(m["id"]) == _full(name)), {})


def _whole(value, lo: int, hi: int) -> int | None:
    """A whole number from a setting, kept between two limits; None if it is not set or not a number."""
    try:
        return max(lo, min(hi, int(str(value).strip())))
    except (TypeError, ValueError):
        return None


def choose(pulled, vram_gb: float | None, skip=(), room_gb: float | None = None) -> dict:
    """Which model this PC should use: {"model", "have", "fits", "tight", "download_gb", "vram_gb"}.

    vram_gb     the card's size, or None if it cannot be told
    room_gb     what the model may take of it beside the game (vram.room_for_model); None:
                worked out from the card's size alone
    skip        models this PC has already failed to load for want of memory

    In order: the best downloaded model that fits; else a downloaded one that does not (it
    is used all the same, and `tight` says the card is over-full: the player chose to have
    it); else the best that fits is offered to download. A card of 8 GB or more that has
    room for none is offered the small one, `tight`: Ollama puts what does not fit on the
    processor, which is slower and still plays. A card of unknown size is offered the small
    one. `fits` False: nothing is downloaded and the card is too small for any, so the
    honest advice is a key."""
    from .. import vram
    pulled = {_full(n) for n in pulled}
    models = [m for m in MODELS if m["id"] not in skip]
    small = models[-1] if models else MODELS[-1]        # the smallest that has not already failed here

    def out(m, have, fits=True, tight=False):
        return {"model": m["id"], "have": have, "fits": fits, "tight": tight,
                "download_gb": m["download_gb"], "vram_gb": m["vram_gb"]}

    if not models:
        return out(small, _full(small["id"]) in pulled, fits=False, tight=True)
    if room_gb is None:
        room_gb = vram.room_for_model(vram_gb)
    have = [m for m in models if _full(m["id"]) in pulled]
    if room_gb is None:                             # a card of unknown size
        return out(have[0], True) if have else out(small, False)
    small_here = _full(small["id"]) in pulled
    for m in have:
        if m["vram_gb"] <= room_gb:
            return out(m, True)
    if have:
        return out(have[-1], True, tight=True)      # the smallest of what is here: the least over
    for m in models:
        if m["vram_gb"] <= room_gb:
            return out(m, False)
    if vram_gb is not None and vram_gb >= LEAST_CARD_GB - 0.5:      # cards report a little under their nominal size
        return out(small, small_here, tight=True)
    return out(small, small_here, fits=False, tight=True)


class OllamaProvider:
    service = SERVICE

    def __init__(self, base_url: str | None = None, model: str | None = None, timeout: float = 30.0,
                 temperature: float = 0.7, num_ctx: int | None = None, wait: bool = True,
                 load_timeout: float = LOAD_TIMEOUT, vram_gb=None, starter=None, vram_used_gb=None,
                 gpu_layers: int | None = None, batch: int | None = None):
        env = os.environ.get
        self.base_url = (base_url or env("NOCTURNE_OLLAMA_URL", DEFAULT_URL)).rstrip("/")
        # No model named: the provider picks one for this PC (`choose`) when it first looks, and keeps
        # to it once that model has loaded: a model is never swapped in the middle of a night.
        named = model or env("NOCTURNE_OLLAMA_MODEL")
        self.auto, self.model = not named, named or DEFAULT_MODEL
        # vram_gb: this PC's graphics memory in gigabytes, a function that returns it, or None (unknown).
        self.vram_gb = vram_gb
        # vram_used_gb: gigabytes of it in use now by every program, a function that returns that, or
        # None (cannot be told). With it, what other open programs hold is counted when the model is chosen.
        self.vram_used_gb = vram_used_gb
        # Two ways to make the model lean less on the graphics card while the game draws beside it,
        # both off unless set (NOCTURNE_OLLAMA_GPU_LAYERS, NOCTURNE_OLLAMA_BATCH): how many of the
        # model's layers sit on the card (the rest run on the processor: slower answers, less card),
        # and how many tokens of the prompt are read in one go (smaller: the card is handed back to
        # the game more often while a long prompt is read). Neither is measured yet.
        self.gpu_layers = _whole(gpu_layers if gpu_layers is not None else env("NOCTURNE_OLLAMA_GPU_LAYERS"), 0, 999)
        self.batch = _whole(batch if batch is not None else env("NOCTURNE_OLLAMA_BATCH"), 16, 2048)
        self._ours_gb = 0.0             # what Ollama held for any model when last asked
        self._room_at = (0.0, None)     # (when, answer): the look at the card is kept for half a minute
        # starter: a function that starts an installed Ollama and says whether it did (the game's helper
        # passes one; test runs and the terminal do not start programs).
        self.starter = starter if self.base_url == DEFAULT_URL else None     # only ever for Ollama's own address on this PC
        self._pinned = False            # the chosen model has loaded: keep to it
        self._too_big: set = set()      # models this PC could not hold
        self._released = False          # a key has taken over: nothing of ours may stay in graphics memory
        self._unloading: threading.Thread | None = None
        self.choice = {"model": self.model, "have": True, "fits": True, "tight": False, "download_gb": 0.0,
                       "vram_gb": _known(self.model).get("vram_gb", 0.0)}
        self._pulling: threading.Thread | None = None
        self._pull = {"percent": 0, "failed": ""}
        self.num_ctx = int(num_ctx or env("NOCTURNE_OLLAMA_CTX", NUM_CTX))
        self.timeout, self.temperature, self.load_timeout = timeout, temperature, load_timeout
        # wait: a question that finds the model not loaded waits for it (test runs, the terminal).
        # The game passes False: the turn is handed back with the "getting ready" card instead.
        self.wait = wait
        self.think = False              # None once a model has said it cannot take the switch
        self.last_usage = None
        self._lock = threading.Lock()
        self._warming: threading.Thread | None = None
        self._warming_now = False       # the loading thread is only looking, not loading yet
        self._warm_error: ProviderError | None = None
        self._told = True               # whether the player has been shown the last failed load
        self._ready_until = 0.0
        check_address(self.base_url, SERVICE)

    # ------------------------------------------------------------ plumbing
    def _call(self, path: str, body: dict | None, timeout: float):
        """One request. Returns the open reply; every failure is a ProviderError."""
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base_url + path, data=data, headers={"Content-Type": "application/json"})
        try:
            return _OPENER.open(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            raise self._classify(e.code, e.read()) from e
        except (socket.timeout, TimeoutError) as e:
            raise ProviderError("timeout", SERVICE) from e
        except (urllib.error.URLError, ConnectionError, OSError) as e:
            reason = getattr(e, "reason", e)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                raise ProviderError("timeout", SERVICE) from e
            raise ProviderError("local_off", SERVICE, detail=str(reason)) from e

    def _classify(self, status: int, body: bytes) -> ProviderError:
        text = body.decode("utf-8", "replace")
        try:
            said = json.loads(text).get("error", text)
        except (ValueError, AttributeError):
            said = text
        said = str(said)
        low = said.lower()
        if status == 404 or "not found" in low:
            kind = "no_model"
        elif "memory" in low or "vram" in low:
            kind = "too_small"
        elif status == 400:
            kind = "bad_request"
        elif status == 408:
            kind = "timeout"
        else:
            kind = "busy"
        return ProviderError(kind, SERVICE, status, said)

    def _json(self, path: str, timeout: float = 5.0) -> dict:
        try:
            with self._call(path, None, timeout) as resp:
                data = json.loads(resp.read())
        except (ValueError, http.client.HTTPException) as e:
            raise ProviderError("busy", SERVICE, detail=f"unreadable reply: {e}") from e
        return data if isinstance(data, dict) else {}

    # ------------------------------------------------------------ is it there, is it loaded
    def _vram(self) -> float | None:
        v = self.vram_gb() if callable(self.vram_gb) else self.vram_gb
        return float(v) if v else None

    def _room(self) -> float | None:
        """What the model may take of the card beside the game (vram.py), or None for an unknown card.
        What Ollama already holds is asked first, so a model of ours left loaded is not counted against us."""
        from .. import vram
        when, room = self._room_at
        if when and time.monotonic() - when < ROOM_KEPT_S:
            return room                 # a Settings screen asks every second or two: one look serves them all
        used = self.vram_used_gb() if callable(self.vram_used_gb) else self.vram_used_gb
        if used is not None:
            try:
                self._ours_gb = sum(float(m.get("size_vram") or 0) for m in self._json("/api/ps").get("models", [])) / 2 ** 30
            except (ProviderError, AttributeError, TypeError, ValueError):
                self._ours_gb = 0.0
        room = vram.room_for_model(self._vram(), used, self._ours_gb)
        self._room_at = (time.monotonic(), room)
        return room

    def on_the_card(self) -> bool:
        """Whether a model of ours is loaded or being loaded now, as far as this process knows.
        Flags only: nothing is asked of Ollama or the PC."""
        loading = self._warming is not None and self._warming.is_alive()
        return (self._pinned or loading) and not self._released

    def status(self) -> dict:
        """{"state", "model", ...}. state: ready, loading, asleep (there, not loaded), pulling (the
        model is downloading: see "percent"), no_model, off, too_small, or busy."""
        out = {"state": "off", "model": self.model}
        warming = (self._warming is not None and self._warming.is_alive()
                   and not self._warming_now and threading.current_thread() is not self._warming)
        try:
            have = [str(m.get("name") or m.get("model") or "") for m in self._json("/api/tags").get("models", [])]
            mine = threading.current_thread()
            working = any(t is not None and t.is_alive() and t is not mine for t in (self._warming, self._pulling))
            if self.auto and self._pinned:
                pass                    # in use: what else has appeared on the PC since does not matter tonight
            elif self.auto and working:
                pass                    # a load or a download of the chosen model is under way: let it finish
            elif self.auto:
                self.choice = choose(have, self._vram(), self._too_big, self._room())
                if self.choice["model"] != self.model:
                    self.model, self._ready_until = self.choice["model"], 0.0
            else:
                known = _known(self.model)
                self.choice = {"model": self.model, "have": _full(self.model) in {_full(n) for n in have},
                               "fits": True, "tight": False, "download_gb": known.get("download_gb", 0.0),
                               "vram_gb": known.get("vram_gb", 0.0)}
            out["model"] = self.model
            want = _full(self.model)
            if (self._pulling is not None and self._pulling.is_alive()
                    and threading.current_thread() is not self._pulling):
                if self._pull["percent"] >= 100:        # downloaded; the same thread is now loading it
                    out["state"] = "loading"
                else:
                    out.update(state="pulling", percent=self._pull["percent"])
                return out
            if not self.choice["have"]:
                out["state"] = "no_model" if self.choice["fits"] else "too_small"
                if self._pull["failed"]:
                    out["download_failed"] = self._pull["failed"]
                return out
            loaded = [m for m in self._json("/api/ps").get("models", [])
                      if _full(str(m.get("name") or m.get("model") or "")) == want]
            if warming:
                out["state"] = "loading"
            elif loaded and (time.monotonic() < self._ready_until
                             or loaded[0].get("context_length") in (None, self.num_ctx)):
                out["state"] = "ready"
            else:                       # not loaded, or loaded by something else with a smaller memory
                out["state"] = "asleep"
            if out["state"] == "asleep" and self._warm_error is not None and self._warm_error.kind == "too_small":
                out["state"] = "too_small"
        except ProviderError as e:
            out["state"] = "off" if e.kind == "local_off" else "busy"
        except (AttributeError, TypeError, ValueError):     # a reply that is not the shape Ollama documents
            out["state"] = "busy"
        return out

    # ------------------------------------------------------------ getting the model, letting it go
    def _download(self) -> None:
        sizes: dict = {}
        self._pull = {"percent": 0, "failed": ""}
        try:
            # Look first, on this thread: which model this PC should have is decided here, not by
            # whoever looked last, and a model that is already there is not downloaded again.
            state = self.status()["state"]
            if state == "off":
                raise ProviderError("local_off", SERVICE)
            if self.choice["have"]:
                self._pull["percent"] = 100
                if not self._released:
                    self._load()
                return
            with self._call("/api/pull", {"model": self.model, "stream": True}, self.load_timeout) as resp:
                for raw in resp:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line:
                        continue
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        continue
                    if event.get("error"):
                        raise ProviderError("busy", SERVICE, detail=str(event["error"]))
                    if event.get("digest") and event.get("total"):
                        sizes[event["digest"]] = (int(event.get("completed") or 0), int(event["total"]))
                        done, total = (sum(x) for x in zip(*sizes.values()))
                        self._pull["percent"] = max(self._pull["percent"], min(99, int(100 * done / max(total, 1))))
                    if event.get("status") == "success":
                        self._pull["percent"] = 100
            if self._pull["percent"] < 100:
                raise ProviderError("busy", SERVICE, detail="the download stopped before it finished")
        except ProviderError as e:
            self._pull["failed"] = e.kind           # Ollama resumes a download where it stopped, so: press again
            return
        except Exception as e:
            self._pull["failed"] = type(e).__name__
            return
        self._warm_error = None
        if not self._released:                      # downloaded: load it straight away, unless a key took over meanwhile
            self._load()

    def pull(self) -> None:
        """Start downloading the model this PC should use, through Ollama. Returns at once;
        `status()` reports "pulling" with a percentage, then loads the model. Only ever
        called because the player asked for it: it is gigabytes."""
        with self._lock:
            t = self._pulling
            if t is None or not t.is_alive():
                self._pull = {"percent": 0, "failed": ""}
                self._pulling = threading.Thread(target=self._download, name="ollama-pull", daemon=True)
                self._pulling.start()

    def unload(self) -> None:
        """A key has taken over: let the model go now, so its graphics memory goes back to the
        game, and keep it gone. A load or a download that is still running is not stopped, but
        when it finishes the model is let go as well. `warm` (the player came back to the free
        AI) lifts this. Returns at once and never raises."""
        self._released = True
        self._ready_until = 0.0
        self._pinned = False
        self._send_unload()

    def _send_unload(self) -> None:
        model = self.model

        def go():
            try:
                with self._call("/api/chat", {"model": model, "messages": [], "keep_alive": 0}, 10) as resp:
                    resp.read()
            except Exception:
                pass
        with self._lock:
            t = self._unloading = threading.Thread(target=go, name="ollama-unload", daemon=True)
            t.start()

    def _settle_unload(self, seconds: float) -> None:
        """An unload that is still on its way must land before anyone looks at what is loaded,
        or the look says "ready" about a model that is about to go."""
        t = self._unloading
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(seconds)

    def _options(self, request: dict | None = None) -> dict:
        out = {"num_ctx": self.num_ctx}
        if self.gpu_layers is not None:
            out["num_gpu"] = self.gpu_layers
        if self.batch is not None:
            out["num_batch"] = self.batch
        if request is not None:
            out.update(num_predict=request["max_tokens"], stop=STOP,
                       temperature=request.get("temperature", self.temperature))
        return out

    def _load(self) -> None:
        """Load the model with the memory size the game uses, by asking it for one word.
        Does nothing if it is already loaded that way. Runs in the background: it records
        how it went and never raises."""
        try:
            self._settle_unload(15)
            self._warming_now = True
            try:
                state = self.status()["state"]
            finally:
                self._warming_now = False
            if state == "ready":
                self._warm_error, self._pinned = None, True
                self._ready_until = max(self._ready_until, time.monotonic() + 60)
                return
            if state == "off" and self.starter is not None and self.starter():
                for _ in range(30):                 # an installed Ollama was not running: it is starting
                    time.sleep(1)
                    state = self.status()["state"]
                    if state != "off":
                        break
            if state in ("ready", "pulling"):
                return
            if state in ("off", "no_model") or (state == "too_small" and not self.choice["have"]):
                kind = {"off": "local_off"}.get(state, state)
                raise ProviderError(kind, SERVICE, detail=self.model)
            body = {"model": self.model, "stream": False, "keep_alive": KEEP_ALIVE_S,
                    "messages": [{"role": "user", "content": "Say: ready"}],
                    "options": {**self._options(), "num_predict": 1}}
            if self.think is not None:
                body["think"] = self.think
            try:
                with self._call("/api/chat", body, self.load_timeout) as resp:
                    resp.read()
            except ProviderError as e:
                if not self._cannot_think(e):
                    raise
                self.think = None
                body.pop("think", None)
                with self._call("/api/chat", body, self.load_timeout) as resp:
                    resp.read()
            self._warm_error, self._pinned = None, True
            self._ready_until = time.monotonic() + KEEP_ALIVE_S - 60
            if self._released:          # a key was chosen while this was loading: do not keep it
                self._ready_until, self._pinned = 0.0, False
                self._send_unload()
        except ProviderError as e:
            self._warm_error, self._told = e, False
            if e.kind == "too_small" and self.auto:
                # A card known to be big enough gets another try later (the game may have been
                # starting beside it). A small or unknown card moves down to the next model.
                room = self._room()
                need = _known(self.model).get("vram_gb", 0)
                smaller = any(m["id"] != self.model and m["id"] not in self._too_big for m in MODELS)
                if smaller and (room is None or room < need):
                    self._too_big.add(self.model)
                    self._warm_error, self._told = None, True
        except Exception as e:
            self._warm_error, self._told = ProviderError("busy", SERVICE, detail=f"{type(e).__name__}: {e}"), False

    def warm(self, wait: bool = False) -> None:
        """Start loading the model if it is not loaded. Returns at once unless `wait`."""
        self._released = False
        with self._lock:
            t = self._warming
            if t is None or not t.is_alive():
                t = self._warming = threading.Thread(target=self._load, name="ollama-warm", daemon=True)
                t.start()
        if wait:
            t.join()

    def _make_ready(self) -> None:
        self._released = False          # a question is being asked of it: it is in use again
        self._settle_unload(3)
        if time.monotonic() < self._ready_until:
            return
        state = self.status()["state"]
        if state == "ready":
            self._ready_until = time.monotonic() + 60       # look again in a minute, not on every line
            return
        if state == "off":
            raise ProviderError("local_off", SERVICE)
        if state == "no_model":
            raise ProviderError("no_model", SERVICE, detail=self.model)
        if state == "busy":
            raise ProviderError("busy", SERVICE)
        if state == "too_small" and not self.choice["have"]:
            raise ProviderError("too_small", SERVICE)
        if state == "pulling":
            raise ProviderError("loading", SERVICE, detail="downloading")
        if state == "loading" and not self.wait:
            raise ProviderError("loading", SERVICE)
        # Not loaded. If the last load failed, say so once (never "getting ready" for ever),
        # and let the question after that start a fresh load: memory may have been freed.
        failed = self._warm_error
        if failed is not None and not self._told:
            self._told = True
            raise ProviderError(failed.kind, SERVICE, failed.status, failed.detail)
        self.warm(wait=self.wait)
        if not self.wait:
            raise ProviderError("loading", SERVICE)
        if self._warm_error is not None:
            self._told = True
            raise self._warm_error

    # ------------------------------------------------------------ a turn
    def fit(self, messages: list, max_tokens: int) -> list:
        """Ollama cuts what does not fit the model's memory without saying so, and it may cut
        the wrong end. So the oldest exchanges are dropped here, a question and its answer
        together, until the rest fits with room for the reply. The prompt and this turn's
        question are never dropped. Five exchanges go at a time, so what Ollama has already
        read stays the same for several turns. What was said in a dropped exchange is not
        carried anywhere for that turn; it takes a night of very long questions to get here."""
        room = (self.num_ctx - max_tokens - 256) * CHARS_PER_TOKEN
        head, talk, last = messages[:1], messages[1:-1], messages[-1:]
        fixed = sum(len(m["content"]) for m in head + last)
        while talk and fixed + sum(len(m["content"]) for m in talk) > room:
            talk = talk[10:]
        return head + talk + last

    def body(self, request: dict) -> dict:
        messages = chat_messages(request)
        if request.get("reminder") and messages[-1]["role"] == "user":
            messages[-1] = {**messages[-1], "content": messages[-1]["content"] + "\n" + request["reminder"]}
        messages = self.fit(messages, request["max_tokens"])
        body = {"model": self.model, "stream": True, "keep_alive": KEEP_ALIVE_S,
                "messages": messages, "options": self._options(request)}
        if self.think is not None:
            body["think"] = self.think
        if request.get("suspect") == "judge":
            body["format"] = "json"
        return body

    @staticmethod
    def _cannot_think(e: ProviderError) -> bool:
        return e.status == 400 and "think" in e.detail.lower()

    def _chat(self, request: dict):
        try:
            resp = self._call("/api/chat", self.body(request), self.timeout)
        except ProviderError as e:
            if not self._cannot_think(e):
                raise
            self.think = None           # this model has no thinking to switch off: do not send the switch
            resp = self._call("/api/chat", self.body(request), self.timeout)
        started = False
        try:
            with resp:
                for raw in resp:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line:
                        continue
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        raise ProviderError("busy", SERVICE, detail="unreadable reply")
                    if event.get("error"):
                        raise self._classify(500, line.encode())
                    text = (event.get("message") or {}).get("content")
                    if text:
                        started = True
                        yield text
                    if event.get("done"):
                        self.last_usage = {"prompt_tokens": event.get("prompt_eval_count", 0),
                                           "completion_tokens": event.get("eval_count", 0),
                                           "load_ms": round(event.get("load_duration", 0) / 1e6),
                                           "prompt_ms": round(event.get("prompt_eval_duration", 0) / 1e6)}
                        break
        except ProviderError as e:
            # Mid-sentence it is passing trouble, whatever it was: the suspect covers.
            raise ProviderError("busy", SERVICE, detail=e.detail) if started and e.setup else e
        except (socket.timeout, TimeoutError) as e:
            raise ProviderError("timeout", SERVICE) from e
        except (http.client.HTTPException, ConnectionError, OSError, ValueError) as e:
            raise ProviderError("busy", SERVICE, detail=f"{type(e).__name__}: {e}") from e
        if not started:                 # it thought, or stopped, and said nothing
            raise ProviderError("busy", SERVICE, detail="empty reply")
        self._ready_until, self._pinned = time.monotonic() + KEEP_ALIVE_S - 60, True

    def stream(self, request: dict):
        self._make_ready()
        try:
            if request.get("suspect") == "judge":
                yield from self._chat(request)
            else:
                yield from tidy(self._chat(request), names=(str(request.get("suspect", "")),))
        except ProviderError:
            self._ready_until = 0.0     # whatever it was, look before the next question instead of trusting
            raise
