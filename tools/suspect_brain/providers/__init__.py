"""Model providers. A provider is anything with

    stream(request) -> iterator of text chunks

where `request` is the dict from prompt.build_request: {"system": [stable,
unlocked], "messages": [...], "max_tokens": n, "suspect": id}. Which one ships
is a setting, not a rebuild: local (on the player's PC, D16), online (a hosted
service with a key, which can be the player's own), or a stand-in for tests.
"""
from __future__ import annotations

import os


def make(name: str | None = None, **kw):
    name = name or os.environ.get("NOCTURNE_PROVIDER", "mock")
    if name == "mock":
        from .mock import MockProvider
        return MockProvider(**kw)
    if name == "leaky":
        from .mock import LeakyMockProvider
        return LeakyMockProvider(**kw)
    if name == "anthropic":
        from .anthropic import AnthropicProvider
        return AnthropicProvider(**kw)
    if name == "local":
        from .openai_compat import OpenAICompatProvider
        return OpenAICompatProvider(**kw)
    if name == "online":
        from .openai_compat import online
        return online(**kw)
    raise ValueError(f"unknown provider {name!r}: use local, online, anthropic, mock or leaky")
