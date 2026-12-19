"""OpenAI (GPT), xAI (Grok) and Google (Gemini) with the player's own key. All
three speak the chat completions streaming format, so they share one class and differ only in what
catalog.py says about them. Standard library only. NOT YET RUN LIVE: no key
was available where this was written.

What is tuned for the shortest wait before a suspect's first word:
- The reply streams, and the engine speaks each sentence as it completes.
- Thinking is set as low as each model allows ("none" where the model takes
  it), because a suspect's line is short and the rules already decided what
  may be said.
- The long prompt is the same on every turn of a game, so both services serve
  it from their cache: about a tenth of the price and a quicker start. Each
  game sends one steady id so its turns land on the same cache.

Left out on purpose: `temperature` and `stop`. The newer models that think
before answering reject them, and the guard already cuts a reply that runs on.
"""
from __future__ import annotations

from . import catalog
from ._chat_http import stream_chat
from .errors import ProviderError
from .openai_compat import chat_messages

THINKING_ROOM = 1500     # these models count hidden thinking against the reply limit


class HostedChatProvider:
    def __init__(self, service: str, api_key: str | None = None, model: str | None = None,
                 base_url: str | None = None, timeout: float = 20.0):
        self.service_id = catalog.ALIASES.get(service, service)
        svc = catalog.service(self.service_id)
        self.service = svc["name"]
        self.spec = catalog.model(self.service_id, model)
        self.model = self.spec["id"]
        self.base_url = (base_url or svc["base_url"]).rstrip("/")
        self.api_key, self.timeout = (api_key or "").strip(), timeout
        self.last_usage = None

    def body(self, request: dict) -> dict:
        room = THINKING_ROOM if self.spec.get("thinks") else 0
        body = {"model": self.model, "stream": True, "messages": chat_messages(request),
                "max_completion_tokens": request["max_tokens"] + room,
                **self.spec.get("extra", {})}
        if self.service_id == "openai":
            body["stream_options"] = {"include_usage": True}      # token counts, for the cost log
            body["prompt_cache_key"] = self._cache_id(request)
        return body

    def headers(self, request: dict) -> dict:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if self.service_id == "grok":
            headers["x-grok-conv-id"] = self._cache_id(request)   # keeps a game on one cache
        return headers

    @staticmethod
    def _cache_id(request: dict) -> str:
        return f"nocturne-{request.get('game', 'game')}-{request['suspect']}"

    def _usage(self, usage: dict) -> None:
        self.last_usage = usage

    def stream(self, request: dict):
        if not self.api_key:
            raise ProviderError("no_key", self.service)
        yield from stream_chat(self.base_url + "/chat/completions", self.body(request), self.headers(request),
                               self.service, self.timeout, on_usage=self._usage,
                               free=bool(self.spec.get("free_daily")))
