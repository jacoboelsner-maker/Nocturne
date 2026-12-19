"""A small model on the player's PC: the release route Jacob chose.

Talks to any server that speaks the OpenAI chat-completions streaming format,
which llama.cpp's server, Ollama and LM Studio all do. Standard library only.
NOT YET RUN AGAINST A REAL MODEL (none was available where this was written).

    NOCTURNE_LOCAL_URL     default http://127.0.0.1:8080/v1   (llama.cpp server)
    NOCTURNE_LOCAL_MODEL   default "local"
    NOCTURNE_LOCAL_KEY     optional, for a hosted service with the same format

Built for small models:
- The long part of the prompt never changes within a game, and `cache_prompt`
  tells llama.cpp to keep it evaluated, so each turn only processes the new line.
- Stop sequences cut a model that starts writing the detective's next line.
- Replies are capped short: suspects speak one to four sentences.
"""
from __future__ import annotations

import json
import os
import urllib.request

STOP = ["\nThe detective says:", "\n(The detective", "⟦DIR", "\nDetective:"]


class OpenAICompatProvider:
    def __init__(self, base_url: str | None = None, model: str | None = None, api_key: str | None = None,
                 timeout: float = 20.0, temperature: float = 0.7, llama_cpp: bool = True):
        env = os.environ.get
        self.base_url = (base_url or env("NOCTURNE_LOCAL_URL", "http://127.0.0.1:8080/v1")).rstrip("/")
        self.model = model or env("NOCTURNE_LOCAL_MODEL", "local")
        self.api_key = api_key or env("NOCTURNE_LOCAL_KEY", "")
        self.timeout, self.temperature, self.llama_cpp = timeout, temperature, llama_cpp

    def body(self, request: dict) -> dict:
        body = {"model": self.model, "stream": True, "max_tokens": request["max_tokens"],
                "temperature": request.get("temperature", self.temperature), "stop": STOP,
                "messages": [{"role": "system", "content": "\n\n".join(b for b in request["system"] if b)}]
                + request["messages"]}
        if self.llama_cpp:
            body["cache_prompt"] = True
        return body

    def stream(self, request: dict):
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.base_url + "/chat/completions",
                                     data=json.dumps(self.body(request)).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                choices = json.loads(data).get("choices") or [{}]
                text = (choices[0].get("delta") or {}).get("content")
                if text:
                    yield text


def online(base_url: str | None = None, model: str | None = None, api_key: str | None = None, **kw):
    """The same adapter pointed at a hosted service, with a key. The key can be
    the player's own, typed into the game's settings: it stays on their PC and
    goes only to the service they chose. Any service with the OpenAI chat
    format works (xAI's Grok, OpenAI, OpenRouter, Groq and others).

        NOCTURNE_ONLINE_URL     for example https://api.x.ai/v1
        NOCTURNE_ONLINE_MODEL   the service's model name
        NOCTURNE_ONLINE_KEY     the key
    """
    env = os.environ.get
    base_url, model, api_key = (base_url or env("NOCTURNE_ONLINE_URL"), model or env("NOCTURNE_ONLINE_MODEL"),
                                api_key or env("NOCTURNE_ONLINE_KEY"))
    if not (base_url and model and api_key):
        raise RuntimeError("The online provider needs NOCTURNE_ONLINE_URL, NOCTURNE_ONLINE_MODEL and NOCTURNE_ONLINE_KEY.")
    return OpenAICompatProvider(base_url=base_url, model=model, api_key=api_key, llama_cpp=False, **kw)
