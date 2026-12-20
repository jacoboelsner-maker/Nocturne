"""An optional online voice on the player's own Google key (proposal P6, not switched on).

NEVER RUN AGAINST THE REAL SERVICE. Written from Google's speech-generation page as
read on 2026-12-20 (model gemini-3.8-flash-lite-tts, one request per sentence, a WAV
back). The first live run needs a key; the request shape is the thing to check. The key
is read from the NOCTURNE_GEMINI_KEY environment variable, not yet from the key store.

Why it is here: this voice can act. It takes a style sentence with every line
("near a whisper, afraid"), which the on-device voice cannot do. Why it is not the
default: it needs a key and the internet, the free allowance is unpublished, Google
may use free-tier text to improve its products, and it does not report when each
sound is spoken, so the lip sync is estimated from the text.
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request

from .. import casting, text as words
from .base import Clip, VoiceError, pcm_from_wav

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiVoice:
    name = "gemini"
    local = False           # text goes to Google: only ever text the guard has passed (no early start)

    def __init__(self, api_key: str | None = None, model: str = "gemini-3.8-flash-lite-tts", timeout: float = 20.0,
                 opener=None):
        self.key = api_key or os.environ.get("NOCTURNE_GEMINI_KEY")
        self.model, self.timeout = model, timeout
        self._open = opener or urllib.request.urlopen      # tests pass a stand-in

    def warm(self) -> None:
        if not self.key:
            raise VoiceError("no Google key saved for the online voice", setup=True)

    def request(self, text: str, suspect: str, register: str) -> dict:
        s = casting.settings(suspect, register)
        pace = "speaking slowly" if s["wpm"] < 115 else "speaking quickly" if s["wpm"] > 165 else "at an unhurried pace"
        return {"contents": [{"role": "user", "parts": [{
                    "text": words.spoken(text),
                    "speech_metadata": {"style": f"{s['gemini']['style']} Now: {s['style']}, {pace}."}}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"voice": s["gemini"]["voice"]}},
                                     "responseFormat": {"audio": {"mimeType": "AUDIO_WAV"}}}}

    def say(self, text: str, suspect: str, register: str = "calm") -> Clip:
        self.warm()
        t0 = time.perf_counter()
        req = urllib.request.Request(URL.format(model=self.model), method="POST",
                                     data=json.dumps(self.request(text, suspect, register)).encode(),
                                     headers={"x-goog-api-key": self.key, "Content-Type": "application/json"})
        try:
            with self._open(req, timeout=self.timeout) as r:
                body = json.loads(r.read())
            data = base64.b64decode(body["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            pcm, rate = pcm_from_wav(data)
        except urllib.error.HTTPError as e:
            raise VoiceError(f"the online voice refused the request ({e.code})", setup=e.code in (400, 401, 403)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise VoiceError(f"the online voice could not be reached ({type(e).__name__})") from None
        except (KeyError, IndexError, ValueError, TypeError) as e:
            raise VoiceError(f"the online voice sent something unreadable ({type(e).__name__})") from None
        return Clip(pcm, rate, None, synth_ms=(time.perf_counter() - t0) * 1000, backend=self.name)
