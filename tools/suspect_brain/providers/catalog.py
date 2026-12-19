"""The online services a player can bring a key for, and the models offered on
each. This is the one place model names and prices live: the Settings screen,
the cost estimate and the providers all read it.

Names and prices were checked on the services' own pages on 2026-12-19 (links
in docs/AI_KEY_SETUP.md). Models are retired every year or two, so this file
needs a look before each release. Prices are US dollars per million tokens:
(input, cached input, output). `cache_write` is what the first, uncached pass
costs when the service charges extra to store it.

Each service offers two choices and no more (STYLE.md: no deep menus):
  "best"  the model we expect to act and lie most convincingly
  "fast"  the quickest and cheapest one that might still hold character
Which is the better default is not known until the interrogation suite has run
on each with a real key. Until then the default is "best".
"""
from __future__ import annotations

CHECKED = "2026-12-19"

SERVICES = {
    "claude": {
        "name": "Claude",
        "company": "Anthropic",
        "key_page": "https://platform.claude.com/settings/keys",
        "key_looks_like": "sk-ant-",
        "free_credit": "None. Credit is bought in advance, $5 minimum.",
        "default": "best",
        "models": {
            "best": {"id": "claude-opus-5-5", "label": "Claude Opus 5.5",
                     "price": (4.00, 0.20, 20.00), "cache_write": 5.00, "thinks": True},
            "fast": {"id": "claude-haiku-5-5", "label": "Claude Haiku 5.5",
                     "price": (0.10, 0.01, 0.50), "cache_write": 0.125, "thinks": False},
        },
    },
    "openai": {
        "name": "OpenAI",
        "company": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "key_page": "https://platform.openai.com/api-keys",
        "key_looks_like": "sk-",
        "free_credit": "None listed. The free tier cannot use these models.",
        "default": "best",
        "models": {
            # gpt-6.2-sol refuses reasoning "none"; "low" is its floor.
            "best": {"id": "gpt-6.2-sol", "label": "GPT-6.2 Sol",
                     "price": (2.00, 0.10, 10.00), "cache_write": 2.50, "thinks": True,
                     "extra": {"reasoning_effort": "low"}},
            "fast": {"id": "gpt-6-luna", "label": "GPT-6 Luna",
                     "price": (0.10, 0.01, 0.50), "cache_write": 0.125, "thinks": False,
                     "extra": {"reasoning_effort": "none"}},
        },
    },
    "grok": {
        "name": "Grok",
        "company": "xAI",
        "base_url": "https://api.grok.com/v1",          # xAI's docs moved here from api.x.ai
        "key_page": "https://console.x.ai",
        "key_looks_like": "xai-",
        "free_credit": "None. The old free monthly credits ended in 2025.",
        "default": "best",
        "models": {
            "best": {"id": "grok-4.7", "label": "Grok 4.7",
                     "price": (2.00, 0.50, 6.00), "thinks": True,
                     "extra": {"reasoning_effort": "low"}},
            "fast": {"id": "grok-4.20-0309-non-reasoning", "label": "Grok 4.20 (quick)",
                     "price": (1.25, 0.20, 2.50), "thinks": False},
        },
    },
}

ALIASES = {"anthropic": "claude", "gpt": "openai", "chatgpt": "openai", "xai": "grok"}


def service(name: str) -> dict:
    name = ALIASES.get(name, name)
    if name not in SERVICES:
        raise ValueError(f"unknown AI service {name!r}: use claude, openai or grok")
    return SERVICES[name]


def model(service_name: str, choice: str | None = None) -> dict:
    """`choice` is "best", "fast" or an exact model id (for QA comparison runs)."""
    svc = service(service_name)
    choice = choice or svc["default"]
    if choice in svc["models"]:
        return svc["models"][choice]
    for m in svc["models"].values():
        if m["id"] == choice:
            return m
    return {"id": choice, "label": choice, "price": None, "thinks": True}
