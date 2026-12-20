"""One error type for every way an online AI service can fail, with words the
player can act on. Providers raise `ProviderError`; nothing above them needs to
know which service it was.

    kind             what happened                         the turn
    no_key           no key saved, and no AI on this PC    does not happen
    bad_key          the service rejected the key          does not happen
    no_credit        the account has no credit left        does not happen
    daily_limit      the free daily allowance is used up   does not happen
    blocked          the key may not use this model/region does not happen
    model_gone       the model name is unknown or retired  does not happen
    offline          no internet, or the service unreachable  does not happen
    local_off        no key, and Ollama is not running     does not happen
    no_model         Ollama runs but has no model yet      does not happen
    too_small        this PC cannot hold the model         does not happen
    loading          the model on this PC is still loading does not happen
    rate_limited     too many requests for now             suspect stalls in character
    busy             the service is overloaded or failing  suspect stalls in character
    timeout          no answer in time                     suspect stalls in character
    declined         the service refused to write the line suspect stalls in character
    bad_request      the service rejected our request      suspect stalls in character

"Does not happen" (SETUP kinds) means the engine takes the turn back: nothing
is spoken, nothing changes, and the game shows the message with a button to
Settings. The others are passing trouble: the suspect covers with a written
line, as for any model failure, and the game may show a small notice.

No message here ever contains the key.
"""
from __future__ import annotations

SETUP = ("no_key", "bad_key", "no_credit", "daily_limit", "blocked", "model_gone", "offline",
         "local_off", "no_model", "too_small", "loading")
# The free AI on this PC (Ollama). These reach the player as they are, key or no key.
LOCAL = ("local_off", "no_model", "too_small", "loading")

# kind -> (title, what the player reads). {service} is the service's name.
TEXT = {
    "no_key": ("No AI key yet",
               "No key is saved and the AI on this PC is not running. Add a key in Settings."),
    "bad_key": ("That key was not accepted",
                "{service} did not accept the key. Check it was pasted whole, or make a new one."),
    "no_credit": ("The AI account is out of credit",
                  "Your {service} account has no credit left. Add credit on their site, then try again."),
    "daily_limit": ("Today's free allowance is used up",
                    "{service}'s free allowance for today is spent. It resets overnight, or use another service."),
    "blocked": ("This key cannot be used here",
                "{service} will not let this key use the chosen model. Try the other model, or check the account."),
    "model_gone": ("That AI model is not available",
                   "{service} no longer offers the chosen model to this key. Pick another model in Settings."),
    "offline": ("No connection",
                "Nocturne could not reach {service}. Check the internet connection and try again."),
    "local_off": ("The free AI is not running",
                  "The free AI on this PC (Ollama) is not running. Start Ollama and ask again, or add a key in Settings."),
    "no_model": ("The free AI is not downloaded yet",
                 "The suspects' model is not downloaded yet. In a terminal run: ollama pull gemma4:12b. "
                 "Or add a key in Settings."),
    "too_small": ("This PC cannot run the free AI",
                  "The free AI needs more graphics memory than this PC has to spare. Add your own key in Settings to play."),
    "loading": ("The suspects are getting ready",
                "The AI on this PC is still loading. The first time takes a minute or two. Ask again shortly."),
    "rate_limited": ("One moment",
                     "{service} is asking us to slow down. Wait a few seconds and ask again."),
    "busy": ("The AI service is busy",
             "{service} is having trouble right now. Ask again in a moment."),
    "timeout": ("No answer in time",
                "{service} took too long to answer. Ask again."),
    "declined": ("The line was declined",
                 "{service} declined to write that answer. Try putting the question another way."),
    "bad_request": ("Something went wrong",
                    "{service} rejected the request. This is a fault in the game, not in your key."),
}


class ProviderError(RuntimeError):
    def __init__(self, kind: str, service: str = "The AI service", status: int | None = None,
                 detail: str = "", retry_after: float | None = None):
        if kind not in TEXT:
            raise ValueError(f"unknown kind {kind!r}")
        self.kind, self.service, self.status = kind, service, status
        self.detail = detail[:300]              # the service's own words, for the log only
        self.retry_after = retry_after
        self.started = False                    # True once words had begun to arrive
        self.title = TEXT[kind][0]
        self.message = TEXT[kind][1].format(service=service)
        super().__init__(f"{kind}: {self.message}")

    @property
    def setup(self) -> bool:
        """True when asking again cannot help until the player changes something."""
        return self.kind in SETUP

    def to_dict(self) -> dict:
        """What the game shows. `action` says which button to offer."""
        out = {"kind": self.kind, "title": self.title, "message": self.message,
               "action": "settings" if self.kind in ("no_key", "bad_key", "daily_limit", "blocked", "model_gone",
                                                      "local_off", "no_model", "too_small")
               else "retry"}
        if self.retry_after:
            out["retry_after_s"] = round(self.retry_after, 1)
        return out
