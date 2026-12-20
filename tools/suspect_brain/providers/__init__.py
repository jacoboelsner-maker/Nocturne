"""Model providers. A provider is anything with

    stream(request) -> iterator of text chunks

where `request` is the dict from prompt.build_request: {"system": [stable,
unlocked], "messages": [...], "max_tokens": n, "suspect": id}. A provider
raises `errors.ProviderError` when its service fails.

Which one runs is a setting, not a rebuild (DECISIONS D13):

    claude, openai, grok, gemini   the player's own key, the default way to play
    local (or ollama)      a model on the player's PC through Ollama: free, no key,
                           and what answers when no key is saved (D35)
    llamacpp               the same idea through a llama.cpp or LM Studio server
    online                 any other hosted service with the OpenAI chat format
    mock, leaky            stand-ins for tests
"""
from __future__ import annotations

import os

from .errors import ProviderError

__all__ = ["make", "ProviderError"]


def make(name: str | None = None, **kw):
    name = name or os.environ.get("NOCTURNE_PROVIDER", "mock")
    if name == "mock":
        from .mock import MockProvider
        return MockProvider(**kw)
    if name == "leaky":
        from .mock import LeakyMockProvider
        return LeakyMockProvider(**kw)
    if name in ("claude", "anthropic"):
        from .anthropic import AnthropicProvider
        return AnthropicProvider(**kw)
    if name in ("openai", "gpt", "chatgpt", "grok", "xai", "gemini", "google"):
        from . import catalog
        from .hosted import HostedChatProvider
        sid = catalog.ALIASES.get(name, name)
        kw.setdefault("api_key", os.environ.get(f"NOCTURNE_{sid.upper()}_KEY"))
        return HostedChatProvider(name, **kw)
    if name in ("local", "ollama"):
        from .ollama import OllamaProvider
        return OllamaProvider(**kw)
    if name in ("llamacpp", "lmstudio"):
        from .openai_compat import OpenAICompatProvider
        return OpenAICompatProvider(**kw)
    if name == "online":
        from .openai_compat import online
        return online(**kw)
    if name == "player":            # whatever the player set up in Settings
        from ..player_ai import PlayerAI
        return PlayerAI(**kw)
    raise ValueError(f"unknown provider {name!r}: use claude, openai, grok, gemini, local, llamacpp, online, player, mock or leaky")
