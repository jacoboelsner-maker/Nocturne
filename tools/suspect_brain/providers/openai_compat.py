"""Any server that speaks the OpenAI chat-completions streaming format.

Used two ways:
- `--provider llamacpp`: a small model on the player's PC through llama.cpp's
  server or LM Studio. (Ollama has its own route, ollama.py, which is what
  `--provider local` and no-key play use.)
- `--provider online`: any other hosted service with this format and a key
  (OpenRouter, Groq and so on). OpenAI and Grok have their own tuned routes in
  hosted.py; Claude has its own in anthropic.py.

Standard library only. NOT YET RUN AGAINST A REAL MODEL.

    NOCTURNE_LOCAL_URL     default http://127.0.0.1:8080/v1   (llama.cpp server)
    NOCTURNE_LOCAL_MODEL   default "local"
    NOCTURNE_LOCAL_KEY     optional

Built for small models:
- The long part of the prompt never changes within a game, and `cache_prompt`
  tells llama.cpp to keep it evaluated, so each turn only processes the new line.
- Stop sequences cut a model that starts writing the detective's next line.
- Replies are capped short: suspects speak one to four sentences.
"""
from __future__ import annotations

import os

from ._chat_http import stream_chat

STOP = ["\nThe detective says:", "\n(The detective", "⟦DIR", "\nDetective:"]


def chat_messages(request: dict) -> list:
    return ([{"role": "system", "content": "\n\n".join(b for b in request["system"] if b)}]
            + request["messages"])


class OpenAICompatProvider:
    service = "The AI on this PC"

    def __init__(self, base_url: str | None = None, model: str | None = None, api_key: str | None = None,
                 timeout: float = 20.0, temperature: float = 0.7, llama_cpp: bool = True):
        env = os.environ.get
        self.base_url = (base_url or env("NOCTURNE_LOCAL_URL", "http://127.0.0.1:8080/v1")).rstrip("/")
        self.model = model or env("NOCTURNE_LOCAL_MODEL", "local")
        self.api_key = api_key or env("NOCTURNE_LOCAL_KEY", "")
        self.timeout, self.temperature, self.llama_cpp = timeout, temperature, llama_cpp
        if not llama_cpp:
            self.service = "The AI service"
        self.last_usage = None

    def body(self, request: dict) -> dict:
        body = {"model": self.model, "stream": True, "max_tokens": request["max_tokens"],
                "temperature": request.get("temperature", self.temperature), "stop": STOP,
                "messages": chat_messages(request)}
        if self.llama_cpp:
            body["cache_prompt"] = True
        return body

    def headers(self, request: dict) -> dict:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    def _usage(self, usage: dict) -> None:
        self.last_usage = usage

    def stream(self, request: dict):
        yield from stream_chat(self.base_url + "/chat/completions", self.body(request), self.headers(request),
                               self.service, self.timeout, on_usage=self._usage)


def online(base_url: str | None = None, model: str | None = None, api_key: str | None = None, **kw):
    """The same adapter pointed at any hosted service with this format.

        NOCTURNE_ONLINE_URL     for example https://openrouter.ai/api/v1
        NOCTURNE_ONLINE_MODEL   the service's model name
        NOCTURNE_ONLINE_KEY     the key
    """
    env = os.environ.get
    base_url, model, api_key = (base_url or env("NOCTURNE_ONLINE_URL"), model or env("NOCTURNE_ONLINE_MODEL"),
                                api_key or env("NOCTURNE_ONLINE_KEY"))
    if not (base_url and model and api_key):
        raise RuntimeError("The online provider needs NOCTURNE_ONLINE_URL, NOCTURNE_ONLINE_MODEL and NOCTURNE_ONLINE_KEY.")
    return OpenAICompatProvider(base_url=base_url, model=model, api_key=api_key, llama_cpp=False, **kw)
