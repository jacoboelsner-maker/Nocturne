"""The player's choice of AI service, their key, and the provider built from
them. This is what the first-launch prompt and the Settings screen talk to
(spec: docs/AI_KEY_SETUP.md), and what the engine asks for words.

    ai = PlayerAI()
    ai.options()                      everything the Settings screen shows
    ai.test("grok", key="xai-...")    try a key without saving it
    ai.save("grok", "xai-...")        save it and make Grok the active service
    ai.select("grok", "fast")         change service or model
    ai.forget("grok")                 remove a saved key
    Engine(ai)                        `ai.stream(request)` goes to the active service

With no key saved the game still plays: the suspects are voiced by the free AI
on this PC (Ollama, D36). If that is not running, has no model yet, or is still
loading, the player gets a card that says which, and what to do.

The key itself never leaves this object except to the service it belongs to:
`options()` returns only whether one is saved and its last four characters.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from . import keystore, local_setup
from .cost import estimate
from .providers import catalog, make
from .providers.errors import LOCAL as LOCAL_KINDS, ProviderError

LOCAL = "local"         # the optional on-device fallback: no key
CHECK_REQUEST = {"suspect": "check", "max_tokens": 16,
                 "system": ["This is a connection test. Reply with the single word: ready"],
                 "messages": [{"role": "user", "content": "Say ready."}]}


def check(provider) -> dict:
    """Ask a provider for one word. Proves the key, the credit, the model name
    and the connection in one go, and times the wait for the first word."""
    t0, first, text = time.perf_counter(), None, ""
    try:
        for chunk in provider.stream(dict(CHECK_REQUEST)):
            if first is None:
                first = (time.perf_counter() - t0) * 1000
            text += chunk
    except ProviderError as e:
        return {"ok": False, "problem": e.to_dict()}
    except Exception as e:      # a fault of ours, not the player's
        return {"ok": False, "problem": ProviderError("bad_request", detail=f"{type(e).__name__}: {e}").to_dict()}
    if first is None:
        return {"ok": False, "problem": ProviderError("busy", getattr(provider, "service", "The AI service")).to_dict()}
    return {"ok": True, "first_word_ms": round(first), "model": getattr(provider, "model", "")}


class PlayerAI:
    def __init__(self, store=None, settings_path: Path | None = None, factory=make):
        self.store = store if store is not None else keystore.default_store()
        self.path = settings_path or keystore.settings_dir() / "ai_settings.json"
        self.factory = factory
        self._lock = threading.Lock()
        self._provider = None
        # The AI on this PC is one object for the whole session, whatever is selected: it holds
        # the download's progress and what is loaded, and those must not be lost or doubled.
        self._local_provider = None
        self._local_lock = threading.Lock()
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        if not isinstance(saved, dict):
            saved = {}
        # A hand-edited or damaged file must never stop the game from starting: keep only what is well formed.
        service, models = saved.get("service"), saved.get("models")
        self.service = service if isinstance(service, str) and service in (*catalog.SERVICES, LOCAL) else None
        self.models = {s: m for s, m in (models.items() if isinstance(models, dict) else ())
                       if isinstance(m, str) and s in catalog.SERVICES and m in catalog.SERVICES[s]["models"]}

    # ------------------------------------------------------------ settings
    def _write(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"service": self.service, "models": self.models}, indent=1),
                       encoding="utf-8")             # never a key
        tmp.replace(self.path)

    def model_choice(self, service: str) -> str:
        return self.models.get(service) or catalog.SERVICES[service]["default"]

    @property
    def ready(self) -> bool:
        """False means: show the first-launch prompt. The player may skip it; see `using`."""
        return self.service == LOCAL or (self.service in catalog.SERVICES and bool(self.store.get(self.service)))

    @property
    def using(self) -> str:
        """What will actually answer: a service with a saved key, else the AI on this PC."""
        return self.service if self.ready else LOCAL

    def options(self) -> dict:
        services = []
        for sid, svc in catalog.SERVICES.items():
            key = self.store.get(sid)
            services.append({
                "id": sid, "name": svc["name"], "company": svc["company"], "key_page": svc["key_page"],
                "key_looks_like": svc["key_looks_like"], "free_credit": svc["free_credit"],
                "has_key": bool(key), "key_hint": keystore.hint(key),
                "model": self.model_choice(sid),
                "models": [{"choice": c, "label": m["label"], "free_daily": m.get("free_daily", 0),
                            "cost_typical_usd": estimate(sid, c, "typical")["expected_usd"],
                            "cost_heavy_usd": estimate(sid, c, "heavy")["expected_usd"]}
                           for c, m in svc["models"].items()],
            })
        return {"ready": self.ready, "service": self.service, "using": self.using, "services": services,
                "prices_checked": catalog.CHECKED}

    def select(self, service: str, model: str | None = None) -> dict:
        if service != LOCAL:
            service = catalog.ALIASES.get(service, service)
            catalog.service(service)
            if model and model not in catalog.SERVICES[service]["models"]:
                raise ValueError("model must be 'best' or 'fast'")
        with self._lock:
            if model and service != LOCAL:
                self.models[service] = model
            self.service, self._provider = service, None
            self._write()
        self._release_local()
        self.warm()
        return self.options()

    def save(self, service: str, key: str, model: str | None = None) -> dict:
        service = catalog.ALIASES.get(service, service)
        known = catalog.service(service)["models"]      # raises for a service that is not one of ours, before anything is stored
        if model and model not in known:
            raise ValueError("model must be 'best' or 'fast'")
        self.store.set(service, keystore.clean_key(key))
        return self.select(service, model)

    def forget(self, service: str) -> dict:
        service = catalog.ALIASES.get(service, service)
        catalog.service(service)
        self.store.delete(service)
        with self._lock:
            self._provider = None
        self.warm()
        return self.options()

    # ------------------------------------------------------------ checking
    def wrong_service(self, service: str, key: str) -> str | None:
        """A friendly catch for the commonest slip: a key pasted under the wrong service."""
        best = max((s for s in catalog.SERVICES if key.startswith(catalog.SERVICES[s]["key_looks_like"])),
                   key=lambda s: len(catalog.SERVICES[s]["key_looks_like"]), default=None)
        if best and best != service:
            return f"This looks like a {catalog.SERVICES[best]['name']} key. Choose {catalog.SERVICES[best]['name']} above, or paste a {catalog.SERVICES[service]['name']} key."
        return None

    def test(self, service: str | None = None, key: str | None = None, model: str | None = None) -> dict:
        """Test a typed key before saving it, or the saved one when `key` is empty."""
        service = catalog.ALIASES.get(service or self.service or "", service or self.service or "")
        if service == LOCAL:        # never waits for a load: "getting ready" is the answer until it is
            try:
                return check(self._local())
            except ProviderError as e:
                return {"ok": False, "problem": e.to_dict()}
        if service not in catalog.SERVICES:
            return {"ok": False, "problem": ProviderError("no_key").to_dict()}
        name = catalog.SERVICES[service]["name"]
        try:
            key = keystore.clean_key(key) if key else self.store.get(service)
        except ValueError as e:
            return {"ok": False, "problem": {"kind": "bad_key", "title": "That key was not accepted",
                                             "message": str(e), "action": "settings"}}
        if not key:
            return {"ok": False, "problem": ProviderError("no_key", name).to_dict()}
        slip = self.wrong_service(service, key)
        if slip:
            return {"ok": False, "problem": {"kind": "bad_key", "title": "Wrong service for this key",
                                             "message": slip, "action": "settings"}}
        try:
            result = check(self._build(service, api_key=key, model=model or self.model_choice(service)))
        except ProviderError as e:
            result = {"ok": False, "problem": e.to_dict()}
        result["service"] = service
        return result

    # ------------------------------------------------------------ the provider
    def _build(self, name: str, **kw):
        """A provider that cannot even be built (a missing part of the game) is our fault,
        and still has to reach the player as a card, not as a crash."""
        try:
            return self.factory(name, **kw)
        except ProviderError:
            raise
        except Exception as e:
            raise ProviderError("bad_request", detail=f"{type(e).__name__}: {e}") from e

    def provider(self):
        if self.using == LOCAL:
            return self._local()
        with self._lock:
            if self._provider is None:
                self._provider = self._build(self.service, api_key=self.store.get(self.service),
                                              model=self.model_choice(self.service))
            return self._provider

    def _local(self):
        """The AI on this PC. One for the whole session, so a test or a look from Settings never
        starts a second load or a second download beside the game's own."""
        with self._local_lock:
            if self._local_provider is None:
                # wait=False: in the game a question never hangs on a model that is still loading.
                # The helper may start an installed Ollama, and picks the model by this PC's graphics memory.
                self._local_provider = self._build(LOCAL, wait=False, vram_gb=local_setup.video_memory_gb,
                                                   vram_used_gb=local_setup.video_memory_used_gb,
                                                   starter=local_setup.start_ollama)
                if self.using != LOCAL and hasattr(self._local_provider, "_released"):
                    self._local_provider._released = True       # a key answers: nothing of ours is to be loaded
            return self._local_provider

    def warm(self) -> None:
        """Start loading the AI on this PC now, if that is what will answer, so the first
        question does not wait for it. Returns at once; never raises."""
        try:
            if self.using == LOCAL:
                warm = getattr(self.provider(), "warm", None)
                if warm:
                    warm()
        except Exception:
            pass

    def local_status(self) -> dict:
        """For the Settings screen: the free AI on this PC, and what is left to do to have it.

        using         true when it is what will answer (no key in use)
        state         ready | loading | asleep (there; it loads when needed) | pulling (downloading: `percent`)
                      | no_model (Ollama is there, the model is not: offer the download, `download_gb`)
                      | off (Ollama is installed and not running: setup starts it)
                      | not_installed (send the player to `download_page`)
                      | too_small (this card cannot hold it: advise a key) | busy
        model         the model chosen for this PC
        vram_gb       this PC's graphics memory, or null if it could not be told
        tight         true when the model does not fit beside the game on this card: it plays, more slowly
        """
        out = {"using": self.using == LOCAL, "state": "off", "model": "", "download_gb": 0.0, "percent": 0,
               "vram_gb": None, "download_page": local_setup.DOWNLOAD_PAGE}
        try:
            p = self._local()
            out.update(p.status())
            choice = getattr(p, "choice", None) or {}
            out["download_gb"] = choice.get("download_gb", 0.0)
            vram = p._vram() if hasattr(p, "_vram") else None
            out["vram_gb"] = round(vram, 1) if vram else None
            out["tight"] = bool(choice.get("tight"))     # the card is over-full with this model beside the game
        except Exception:
            pass
        if out["state"] == "off" and not self._installed():
            out["state"] = "not_installed"
        return out

    def _release_local(self) -> None:
        """A key is what answers: give the model's graphics memory back to the game, and keep it
        back even if a load or a download of ours is still running."""
        p = self._local_provider
        if self.using != LOCAL and p is not None and hasattr(p, "unload") and not getattr(p, "_released", False):
            p.unload()

    def _installed(self) -> bool:
        return bool(local_setup.find_ollama())

    def local_setup(self) -> dict:
        """The one button, "Set up the free AI": does the next thing this PC needs and says where
        it stands. Starts an installed Ollama, or starts the model's download, or starts loading
        it. If Ollama is not installed it does nothing: the answer is `not_installed` and the game
        opens `download_page` in the player's browser. Safe to press again at any time."""
        status = self.local_status()
        try:
            p = self._local()
            if self.using != LOCAL:
                # A key is what answers. Get the free AI in place for later (start Ollama, download
                # the model) but load nothing: the graphics memory is the game's.
                if status["state"] == "off" and getattr(p, "starter", None):
                    p.starter()
                elif status["state"] == "no_model":
                    p.pull()
                    status.update(state="pulling", percent=0)
            elif status["state"] == "off":
                p.warm()                    # the load starts Ollama first, then loads if the model is there
                status["state"] = "loading"
            elif status["state"] == "no_model":
                p.pull()
                status.update(state="pulling", percent=0)
            elif status["state"] == "asleep":
                p.warm()
                status["state"] = "loading"
        except Exception:
            pass
        return status

    def stream(self, request: dict):
        started = False
        try:
            for chunk in self.provider().stream(request):
                started = True
                yield chunk
        except ProviderError as e:
            # The free AI's own cards already say what to do, key or no key. Anything else from
            # a fallback nobody chose comes down to: add a key.
            if e.setup and not started and not self.ready and e.kind not in LOCAL_KINDS:
                raise ProviderError("no_key", detail=e.detail) from e
            raise


def main() -> int:
    """A plain-terminal stand-in for the Settings screen, for the first live runs:

        python -m tools.suspect_brain.player_ai                 show what is set up
        python -m tools.suspect_brain.player_ai grok [fast]     paste a key (hidden), test it, save it
        python -m tools.suspect_brain.player_ai grok --forget
    """
    import getpass
    import sys
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ai = PlayerAI()
    if not args:
        for s in ai.options()["services"]:
            mark = "*" if s["id"] == ai.service else " "
            print(f" {mark} {s['name']:8} key: {s['key_hint'] or 'none':10} model: {s['model']}")
        print(main.__doc__)
        return 0
    service, model = args[0], (args[1] if len(args) > 1 else None)
    if "--forget" in sys.argv:
        ai.forget(service)
        print("Key removed.")
        return 0
    key = getpass.getpass(f"Paste your {service} key (it will not be shown): ")
    result = ai.test(service, key, model)
    if not result["ok"]:
        print(f"{result['problem']['title']}. {result['problem']['message']}")
        return 1
    ai.save(service, key, model)
    print(f"Connected to {result['model']}. First word after {result['first_word_ms']} ms. Key saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
