"""What one play-through costs the player on their own key, per service and
model. An estimate from stated assumptions, not a measurement: the first live
runs log real token counts (`provider.last_usage`) to replace it.

    python -m tools.suspect_brain.cost          prints the table used in the docs

Assumptions (all in ASSUME, change them in one place):
- A typical play-through is 150 question-and-answer exchanges, a heavy one 400
  (the same figures as proposal P1 in DECISIONS.md), spread over three suspects.
- Each exchange sends the suspect's fixed prompt, measured from the real prompt
  builder, the last 16 to 25 exchanges with that suspect, and the new line.
- A reply is about 90 tokens: one to four sentences and the tags.
- Models that think before answering spend about 150 hidden tokens doing so at
  the lowest setting. These bill as output. This is the least certain number.
- 80 percent of turns reuse the service's prompt cache. A turn misses when the
  player has been away from that suspect for more than about five minutes, or
  when old history is trimmed (every tenth exchange).
- Token counts are characters divided by 4. Services count differently, and
  Claude's newer models count roughly a third more, so read every figure as
  "about", give or take a third.
"""
from __future__ import annotations

from . import case_data as case
from .providers import catalog

ASSUME = {
    "exchanges": {"typical": 150, "heavy": 400},
    "question_tokens": 30, "reply_tokens": 90, "direction_tokens": 220,
    "thinking_tokens": 150, "cache_hit_rate": 0.80,
    "history_window": 20,          # average exchanges in view once a conversation is warm
}


def fixed_prompt_tokens() -> int:
    """The unchanging part of the prompt, averaged over the three suspects."""
    from .prompt import stable_block, unlocked_block
    from .state import GameState
    state = GameState()
    chars = [len(stable_block(s, state)) + len(unlocked_block(s, state)) for s in case.SUSPECTS]
    return round(sum(chars) / len(chars) / 4)


def tokens(play: str = "typical") -> dict:
    """Input and output tokens for a whole play-through, split by what the cache can serve."""
    a = ASSUME
    per_suspect = a["exchanges"][play] // len(case.SUSPECTS)
    fixed, pair = fixed_prompt_tokens(), a["question_tokens"] + a["reply_tokens"]
    prefix = fresh = 0
    for n in range(per_suspect):
        prefix += fixed + min(n, a["history_window"]) * pair      # could come from the cache
        fresh += a["direction_tokens"] + a["question_tokens"]     # always new
    k = len(case.SUSPECTS)
    return {"exchanges": per_suspect * k, "prefix": prefix * k, "fresh": fresh * k,
            "reply": per_suspect * k * a["reply_tokens"], "thinking": per_suspect * k * a["thinking_tokens"]}


def estimate(service: str, model: str | None = None, play: str = "typical") -> dict:
    spec = catalog.model(service, model)
    price_in, price_cached, price_out = spec["price"]
    write = spec.get("cache_write", price_in)
    t, hit = tokens(play), ASSUME["cache_hit_rate"]
    out = t["reply"] + (t["thinking"] if spec.get("thinks") else 0)
    no_cache = ((t["prefix"] + t["fresh"]) * price_in + out * price_out) / 1e6
    expected = (t["prefix"] * (hit * price_cached + (1 - hit) * write) + t["fresh"] * price_in
                + out * price_out) / 1e6
    return {"service": service, "model": spec["id"], "label": spec["label"], "play": play,
            "input_tokens": t["prefix"] + t["fresh"], "output_tokens": out,
            "expected_usd": round(expected, 2), "no_cache_usd": round(no_cache, 2)}


def table() -> str:
    rows = ["| Service | Model | Typical (150 exchanges) | Heavy (400 exchanges) | Typical if the cache never helps |",
            "|---|---|---|---|---|"]
    for sid, svc in catalog.SERVICES.items():
        for choice in svc["models"]:
            t, h = estimate(sid, choice, "typical"), estimate(sid, choice, "heavy")
            rows.append(f"| {svc['name']} | {t['label']} ({choice}) | ${t['expected_usd']:.2f} | "
                        f"${h['expected_usd']:.2f} | ${t['no_cache_usd']:.2f} |")
    return "\n".join(rows)


if __name__ == "__main__":
    t = tokens("typical")
    print(f"Fixed prompt: about {fixed_prompt_tokens()} tokens. Typical play-through: about "
          f"{(t['prefix'] + t['fresh']) / 1e6:.2f} million input tokens, {t['reply'] / 1e3:.0f} thousand reply tokens.\n")
    print(table())
