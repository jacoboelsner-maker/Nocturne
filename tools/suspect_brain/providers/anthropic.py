"""Claude, through Anthropic's own API and official SDK, with the player's own
key. NOT YET RUN LIVE: no key was available where this was written.

Needs `pip install anthropic`. The key comes from the game's settings (passed
in as `api_key`). With no key passed, the SDK looks for the developer's own
sign-in (`ant auth login`, or ANTHROPIC_API_KEY), which is how QA runs it.

What is tuned for the shortest wait before a suspect's first word:
- The reply streams, and the engine speaks each sentence as it completes.
- Effort is "low": a suspect's line is short, and the rules already decided
  what may be said. These models choose for themselves how much to think; low
  effort lets them skip it on an easy line.
- The two system blocks and the conversation so far are marked for prompt
  caching, so each turn pays full price only for the new line and starts sooner.

Model names and prices are in catalog.py. Override for QA comparison runs:

    NOCTURNE_ANTHROPIC_MODEL   "best", "fast" or an exact model name
    NOCTURNE_ANTHROPIC_EFFORT  default low
"""
from __future__ import annotations

import os
import time

from . import catalog
from ._chat_http import MAX_WAIT_S
from .errors import ProviderError

SERVICE = "Claude"
OFFICIAL_URL = "https://api.anthropic.com"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
NO_FALLBACK = ("claude-haiku-5-5",)     # this model rejects the fallback setting
THINKING_ROOM = 2000


class AnthropicProvider:
    service = SERVICE

    def __init__(self, api_key: str | None = None, model: str | None = None, effort: str | None = None,
                 base_url: str | None = None, timeout: float = 20.0, max_retries: int = 0):
        try:
            import anthropic
        except ImportError as e:
            raise RuntimeError("The Claude provider needs the SDK: pip install anthropic") from e
        self._sdk = anthropic
        kw = {"timeout": timeout, "max_retries": max_retries}
        self.has_key = bool(api_key and api_key.strip())
        if self.has_key:
            # A player's key goes to Anthropic's own address and nowhere else, whatever
            # this PC's environment says (an ANTHROPIC_BASE_URL left over from other software).
            kw.update(api_key=api_key.strip(), base_url=OFFICIAL_URL)
        if base_url:                                # tests only
            kw["base_url"] = base_url
        self.client = anthropic.Anthropic(**kw)
        self.spec = catalog.model("claude", model or os.environ.get("NOCTURNE_ANTHROPIC_MODEL"))
        self.model = self.spec["id"]
        self.effort = effort or os.environ.get("NOCTURNE_ANTHROPIC_EFFORT", "low")
        self.last_usage = None

    def _params(self, request: dict) -> dict:
        cache = {"type": "ephemeral"}
        system = [{"type": "text", "text": block, "cache_control": cache} for block in request["system"]]
        messages = [{"role": m["role"], "content": [{"type": "text", "text": m["content"]}]}
                    for m in request["messages"]]
        if len(messages) >= 2:      # cache up to the last finished exchange
            messages[-2]["content"][-1]["cache_control"] = cache
        params = {"model": self.model, "max_tokens": request["max_tokens"] + THINKING_ROOM,
                  "system": system, "messages": messages,
                  "output_config": {"effort": self.effort}}
        if self.model not in NO_FALLBACK:
            # If a safety classifier declines a line, the API reruns it on a fallback model.
            params.update(betas=[FALLBACK_BETA], fallbacks="default")
        return params

    def _error(self, e) -> ProviderError:
        """Classify by exception class, status and error type. Never by message."""
        a = self._sdk
        status = getattr(e, "status_code", None)
        etype = getattr(e, "type", None)
        retry_after = None
        response = getattr(e, "response", None)
        if response is not None:
            try:
                retry_after = float(response.headers.get("retry-after"))
            except (TypeError, ValueError):
                pass

        def err(kind):
            return ProviderError(kind, SERVICE, status, str(getattr(e, "message", e)), retry_after)

        if isinstance(e, a.APITimeoutError):
            return err("timeout")
        if isinstance(e, a.APIConnectionError):
            return err("offline")
        if isinstance(e, a.AuthenticationError) or etype == "authentication_error":
            return err("bad_key")
        if status == 402 or etype == "billing_error":
            return err("no_credit")
        if isinstance(e, a.PermissionDeniedError) or etype == "permission_error":
            return err("blocked")
        if isinstance(e, a.NotFoundError) or etype == "not_found_error":
            return err("model_gone")
        if isinstance(e, a.RateLimitError) or etype == "rate_limit_error":
            # A monthly spending cap arrives as a 429 with its own code: waiting will not help.
            capped = getattr(e, "error_code", None) == "enforced_spend_limit_reached"
            return err("no_credit" if capped else "rate_limited")
        if etype in ("overloaded_error", "api_error", "timeout_error") or (status or 0) >= 500:
            return err("timeout" if etype == "timeout_error" else "busy")
        return err("bad_request")

    def stream(self, request: dict, sleep=time.sleep):
        """The SDK's own retries are off (they can wait far longer than an interview can).
        Same rule as the other services: one quick second try, only before the first word."""
        try:
            yield from self._stream_once(request)
        except ProviderError as e:
            wait = e.retry_after if e.retry_after is not None else 0.4
            if e.started or e.kind not in ("rate_limited", "busy") or wait > MAX_WAIT_S:
                raise
            sleep(wait)
            yield from self._stream_once(request)

    def _stream_once(self, request: dict):
        a = self._sdk
        started = False
        try:
            with self.client.beta.messages.stream(**self._params(request)) as stream:
                for text in stream.text_stream:
                    started = True
                    yield text
                final = stream.get_final_message()
        except (a.APIStatusError, a.APIConnectionError) as e:
            error = self._error(e)
            if started and error.setup:     # mid-sentence it is always passing trouble
                error = ProviderError("busy", SERVICE, error.status, error.detail)
            error.started = started
            raise error from e
        except (a.AnthropicError, TypeError) as e:  # the SDK found no key to send
            raise ProviderError("bad_request" if self.has_key else "no_key", SERVICE, detail=str(e)) from e
        self.last_usage = final.usage
        if final.stop_reason == "refusal":
            raise ProviderError("declined", SERVICE)    # the engine speaks a safe line instead
