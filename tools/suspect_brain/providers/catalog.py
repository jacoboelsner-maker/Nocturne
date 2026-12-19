"""The online services a player can bring a key for, and the models offered on
each. This is the one place model names and prices live: the Settings screen,
the cost estimate and the providers all read it.

Names and prices were checked on the services' own pages on 2026-12-19 (links
in docs/AI_KEY_SETUP.md), except Gemini Flash-Lite (third-party trackers) and
the Grok address (xAI's docs name api.grok.com; unconfirmed live). Models are retired every year or two, so this file
needs a look before each release. Prices are US dollars per million tokens:
(input, cached input, output). `cache_write` is what the first, uncached pass
costs when the service charges extra to store it.

Each service offers two choices and no more (STYLE.md: no deep menus):
  "best"  the model we expect to act and lie most convincingly
  "fast"  the quickest and cheapest one that might still hold character
The default is "fast" on every service (Jacob, 2026-12-19, D11): a player
should not be spending a dollar a game unless they chose to. Whether the fast
models hold character well enough is for the interrogation suite to show on a
real key; if one does not, that service's default changes here.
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
        "default": "fast",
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
        "default": "fast",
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
        "default": "fast",
        "models": {
            "best": {"id": "grok-4.7", "label": "Grok 4.7",
                     "price": (2.00, 0.50, 6.00), "thinks": True,
                     "extra": {"reasoning_effort": "low"}},
            "fast": {"id": "grok-4.20-0309-non-reasoning", "label": "Grok 4.20 (quick)",
                     "price": (1.25, 0.20, 2.50), "thinks": False},
        },
    },
    # The one service with a free allowance big enough for a play-through and no card
    # needed (checked 2026-12-19). Read docs/AI_KEY_SETUP.md section 6 before promoting it:
    # Google's terms are written for developers, not players, and bar the free allowance
    # for people in the EEA, the UK and Switzerland.
    "gemini": {
        "name": "Gemini",
        "company": "Google",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_page": "https://aistudio.google.com/apikey",
        "key_looks_like": "AIza",
        "free_credit": "A free daily allowance, no card needed. Google does not publish its size; "
                       "developers report about 500 answers a day on the quick model. "
                       "Google may read and learn from what is typed on the free allowance.",
        "default": "fast",
        "models": {
            "best": {"id": "gemini-3.5-flash", "label": "Gemini 3.5 Flash",
                     "price": (1.50, 0.15, 9.00), "thinks": True,
                     "extra": {"reasoning_effort": "low"}},          # free allowance too small: about 20 a day
            "fast": {"id": "gemini-3.5-flash-lite", "label": "Gemini 3.5 Flash-Lite",
                     "price": (0.30, 0.03, 2.50), "thinks": False,   # what it costs once the free allowance is used or billing is on
                     "free_daily": 500},
        },
    },
}

ALIASES = {"anthropic": "claude", "gpt": "openai", "chatgpt": "openai", "xai": "grok", "google": "gemini"}


def service(name: str) -> dict:
    name = ALIASES.get(name, name)
    if name not in SERVICES:
        raise ValueError(f"unknown AI service {name!r}: use claude, openai, grok or gemini")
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
