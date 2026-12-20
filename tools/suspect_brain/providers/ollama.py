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
    NOCTURNE_OLLAMA_MODEL   default gemma4:12b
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
DEFAULT_MODEL = "gemma4:12b"        # 8 GB to download; fits a 12 GB graphics card beside the game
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


class OllamaProvider:
    service = SERVICE

    def __init__(self, base_url: str | None = None, model: str | None = None, timeout: float = 30.0,
                 temperature: float = 0.7, num_ctx: int | None = None, wait: bool = True,
                 load_timeout: float = LOAD_TIMEOUT):
        env = os.environ.get
        self.base_url = (base_url or env("NOCTURNE_OLLAMA_URL", DEFAULT_URL)).rstrip("/")
        self.model = model or env("NOCTURNE_OLLAMA_MODEL", DEFAULT_MODEL)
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
    def status(self) -> dict:
        """{"state", "model"}: ready, loading, asleep (there, not loaded), no_model, off, or too_small."""
        out = {"state": "off", "model": self.model}
        warming = (self._warming is not None and self._warming.is_alive()
                   and not self._warming_now and threading.current_thread() is not self._warming)
        try:
            want = _full(self.model)
            loaded = [m for m in self._json("/api/ps").get("models", [])
                      if _full(str(m.get("name") or m.get("model") or "")) == want]
            if warming:
                out["state"] = "loading"
            elif loaded and (time.monotonic() < self._ready_until
                             or loaded[0].get("context_length") in (None, self.num_ctx)):
                out["state"] = "ready"
            elif loaded:                # loaded by something else with a smaller memory: ours reloads it
                out["state"] = "asleep"
            else:
                have = [_full(str(m.get("name") or m.get("model") or "")) for m in self._json("/api/tags").get("models", [])]
                out["state"] = "asleep" if want in have else "no_model"
            if out["state"] == "asleep" and self._warm_error is not None and self._warm_error.kind == "too_small":
                out["state"] = "too_small"
        except ProviderError as e:
            out["state"] = "off" if e.kind == "local_off" else "busy"
        except (AttributeError, TypeError, ValueError):     # a reply that is not the shape Ollama documents
            out["state"] = "busy"
        return out

    def _options(self, request: dict | None = None) -> dict:
        out = {"num_ctx": self.num_ctx}
        if request is not None:
            out.update(num_predict=request["max_tokens"], stop=STOP,
                       temperature=request.get("temperature", self.temperature))
        return out

    def _load(self) -> None:
        """Load the model with the memory size the game uses, by asking it for one word.
        Does nothing if it is already loaded that way. Runs in the background: it records
        how it went and never raises."""
        try:
            self._warming_now = True
            try:
                state = self.status()["state"]
            finally:
                self._warming_now = False
            if state == "ready":
                self._warm_error = None
                self._ready_until = max(self._ready_until, time.monotonic() + 60)
                return
            if state in ("off", "no_model"):
                raise ProviderError("local_off" if state == "off" else "no_model", SERVICE, detail=self.model)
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
            self._warm_error = None
            self._ready_until = time.monotonic() + KEEP_ALIVE_S - 60
        except ProviderError as e:
            self._warm_error, self._told = e, False
        except Exception as e:
            self._warm_error, self._told = ProviderError("busy", SERVICE, detail=f"{type(e).__name__}: {e}"), False

    def warm(self, wait: bool = False) -> None:
        """Start loading the model if it is not loaded. Returns at once unless `wait`."""
        with self._lock:
            t = self._warming
            if t is None or not t.is_alive():
                t = self._warming = threading.Thread(target=self._load, name="ollama-warm", daemon=True)
                t.start()
        if wait:
            t.join()

    def _make_ready(self) -> None:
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
        self._ready_until = time.monotonic() + KEEP_ALIVE_S - 60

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
