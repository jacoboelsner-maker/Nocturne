"""Claude through the official Anthropic SDK. NOT YET RUN LIVE: no key was
available when this was written (see README, "Needs").

Needs `pip install anthropic` and credentials (`ant auth login`, or
ANTHROPIC_API_KEY). Model and effort come from the environment so the release
choice stays open:

    NOCTURNE_ANTHROPIC_MODEL   default claude-opus-5-5
    NOCTURNE_ANTHROPIC_EFFORT  default low (short spoken lines; less thinking
                               before the first word)

Latency: the two system blocks and the conversation so far are marked for
prompt caching, so each turn only pays for the new line. Whether a smaller,
faster model holds character well enough is exactly what the interrogation
harness is for: run it per model and compare slips and first-word times.
"""
from __future__ import annotations

import os

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    def __init__(self, model: str | None = None, effort: str | None = None):
        try:
            import anthropic
        except ImportError as e:
            raise RuntimeError("The anthropic provider needs the SDK: pip install anthropic") from e
        self.client = anthropic.Anthropic()
        self.model = model or os.environ.get("NOCTURNE_ANTHROPIC_MODEL", "claude-opus-5-5")
        self.effort = effort or os.environ.get("NOCTURNE_ANTHROPIC_EFFORT", "low")
        self.last_usage = None

    def _params(self, request: dict) -> dict:
        cache = {"type": "ephemeral"}
        system = [{"type": "text", "text": block, "cache_control": cache} for block in request["system"]]
        messages = [{"role": m["role"], "content": [{"type": "text", "text": m["content"]}]}
                    for m in request["messages"]]
        if len(messages) >= 2:      # cache up to the last finished exchange
            messages[-2]["content"][-1]["cache_control"] = cache
        return {"model": self.model, "max_tokens": request["max_tokens"] + 2000,   # room for thinking
                "system": system, "messages": messages,
                "output_config": {"effort": self.effort},
                # If a safety classifier declines a line, the API reruns it on a fallback model.
                "betas": [FALLBACK_BETA], "fallbacks": "default"}

    def stream(self, request: dict):
        with self.client.beta.messages.stream(**self._params(request)) as stream:
            for text in stream.text_stream:
                yield text
            final = stream.get_final_message()
        self.last_usage = final.usage
        if final.stop_reason == "refusal":
            raise RuntimeError("the model declined this line")   # the engine speaks a safe line instead
