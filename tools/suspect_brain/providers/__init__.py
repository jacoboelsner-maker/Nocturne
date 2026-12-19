"""Model providers. A provider is anything with

    stream(request) -> iterator of text chunks

where `request` is the dict from prompt.build_request: {"system": [stable,
unlocked], "messages": [...], "max_tokens": n, "suspect": id}. Which one ships
is Jacob's M4 decision; the engine does not care.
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
    if name in ("openai", "local"):
        from .openai_compat import OpenAICompatProvider
        return OpenAICompatProvider(**kw)
    raise ValueError(f"unknown provider {name!r}: use mock, leaky, anthropic, openai or local")
