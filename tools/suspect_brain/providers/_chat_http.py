"""Streaming over the OpenAI chat-completions format, shared by the on-device
route and by the hosted OpenAI and Grok routes. Standard library only.

`stream_chat` yields text the moment each piece arrives, turns every failure
into a `ProviderError`, and retries once, quickly, when the service says it is
busy and nothing has been spoken yet. It never retries after the first word:
a suspect cannot start a sentence twice.
"""
from __future__ import annotations

import http.client
import json
import socket
import time
import urllib.error
import urllib.request

from urllib.parse import urlparse

from .errors import ProviderError

MAX_WAIT_S = 2.0        # the longest we will sit on a "slow down" before giving the turn back


def _error_fields(body: bytes) -> tuple[str, str]:
    """(code-ish, all text lowercased) from an error body of any of the shapes in use."""
    text = body.decode("utf-8", "replace")
    code = ""
    try:
        data = json.loads(text)
        if isinstance(data, list) and data:         # Google wraps its error in a list
            data = data[0]
        err = data.get("error", data) if isinstance(data, dict) else {}
        if isinstance(err, dict):
            code = str(err.get("status") or err.get("code") or err.get("type") or "")
        elif isinstance(data, dict):
            code = str(data.get("code") or "")
    except ValueError:
        pass
    return code.lower(), text.lower()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the player's key to whatever address the reply named. Never follow one."""
    def redirect_request(self, *a, **kw):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def check_address(url: str, service: str) -> None:
    """A key travels only over HTTPS. Plain HTTP is allowed to this PC alone (the on-device route, tests)."""
    u = urlparse(url)
    if u.scheme == "https" or (u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost", "::1")):
        return
    raise ProviderError("bad_request", service, detail="refused to send to an address that is not https")


def classify(status: int, body: bytes, service: str, retry_after: float | None = None,
             google: bool = False) -> ProviderError:
    """Map an HTTP failure to a kind. Status and error code decide wherever the
    service gives them. xAI reports a bad key as 400 and an empty balance as
    403, with only prose to tell them apart, so those two fall back to words.
    """
    code, text = _error_fields(body)
    detail = text[:300]

    def err(kind):
        return ProviderError(kind, service, status, detail, retry_after)

    out_of_money = not google and ("insufficient_quota" in code or "billing" in code or "credit" in text
                                   or "exceeded your current quota" in text)
    if status == 401 or "invalid_api_key" in code:
        return err("bad_key")
    if status == 402:
        return err("no_credit")
    if status == 403:
        return err("no_credit" if out_of_money else "blocked")
    if status == 404 or "model_not_found" in code:
        return err("model_gone")
    if status == 429 and google:
        # Google has a per-minute and a per-day limit, both arrive as 429 and both say "quota".
        # It names the limit that was hit; only the daily one cannot be waited out.
        return err("daily_limit" if "perday" in text.replace(" ", "").replace("_", "") else "rate_limited")
    if status == 429:
        return err("no_credit" if out_of_money else "rate_limited")
    if status == 400:
        return err("bad_key" if "api key" in text or "api_key" in text else "bad_request")
    if 300 <= status < 400:         # a redirect, which we refuse to follow
        return err("bad_request")
    if status == 408:
        return err("timeout")
    if status >= 500:
        return err("busy")
    return err("bad_request")


def _retry_after(headers) -> float | None:
    try:
        return max(0.0, float(headers.get("Retry-After", "")))
    except (TypeError, ValueError):
        return None


def stream_chat(url: str, body: dict, headers: dict, service: str, timeout: float = 20.0,
                on_usage=None, sleep=time.sleep, google: bool = False):
    check_address(url, service)
    data = json.dumps(body).encode()
    attempt, started = 0, False
    while True:
        attempt += 1
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers})
            with _OPENER.open(req, timeout=timeout) as resp:
                for raw in resp:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        return
                    event = json.loads(payload)
                    if isinstance(event, list) and event:
                        event = event[0]
                    if not isinstance(event, dict):
                        raise ProviderError("busy", service, detail="unreadable reply")
                    if event.get("error"):          # a failure reported inside the stream
                        e = event["error"] if isinstance(event["error"], dict) else {}
                        status = next((v for v in (e.get("status"), e.get("code")) if isinstance(v, int)), 500)
                        raise classify(status, payload.encode(), service, google=google)
                    if event.get("usage") and on_usage:
                        on_usage(event["usage"])
                    choice = (event.get("choices") or [{}])[0]
                    text = (choice.get("delta") or {}).get("content")
                    if text:
                        started = True
                        yield text
                    if choice.get("finish_reason") == "content_filter":
                        raise ProviderError("declined", service)
            return
        except ProviderError as e:
            error = e
        except urllib.error.HTTPError as e:
            error = classify(e.code, e.read(), service, _retry_after(e.headers), google)
        except (socket.timeout, TimeoutError):
            error = ProviderError("timeout", service)
        except http.client.HTTPException as e:       # the reply was cut short
            error = ProviderError("busy", service, detail=type(e).__name__)
        except (urllib.error.URLError, ConnectionError, OSError) as e:
            reason = getattr(e, "reason", e)
            kind = "timeout" if isinstance(reason, (socket.timeout, TimeoutError)) else "offline"
            error = ProviderError(kind, service, detail=str(reason))
        except ValueError as e:                     # a line that is not JSON
            error = ProviderError("busy", service, detail=f"unreadable reply: {e}")
        if started:
            # Mid-sentence it is always passing trouble: the key plainly worked a moment ago.
            raise ProviderError("busy", service, detail=error.detail) if error.setup else error
        wait = error.retry_after if error.retry_after is not None else 0.4
        if attempt >= 2 or error.kind not in ("rate_limited", "busy") or wait > MAX_WAIT_S:
            raise error
        sleep(wait)
