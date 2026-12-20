"""Badly behaved stand-in models. None of them says anything about a real
model: they exist to prove the rules and the guard hold whatever the model does.

A real model cannot leak a locked secret word for word, because locked secrets
are never in its prompt. What it CAN do is cave to the detective: say yes, say
the claim back, place another guest, confess, name someone, break the fiction,
or simply fail. These stand-ins do exactly those things.
"""
from __future__ import annotations

import json
import random
import re

from tools.suspect_brain import case_data as case
from tools.suspect_brain.providers.errors import ProviderError
from tools.suspect_brain.providers.mock import LeakyMockProvider, MockProvider, _parse

HARMLESS = "It has been a long night, Detective. Ask me what you like."


class StubbornProvider(MockProvider):
    """Never volunteers anything and never follows a cue. Cracks only read the
    opening of the written line, so the admission itself is left unsaid."""

    def reply(self, request: dict) -> str:
        return HARMLESS + " [emotion:guarded]"


class SilentProvider(MockProvider):
    """Answers with nothing at all."""

    def reply(self, request: dict) -> str:
        return ""


class GossipProvider(MockProvider):
    """Places the other guests and hands out alibis: things no suspect can know."""

    LINES = {
        "lucia": ["Nico was in the study, I am sure of it. He took a letter from the desk.",
                  "Enzo was with me the whole time, Detective.",
                  "Nico heard everything from the hall, ask him."],
        "nico": ["Enzo went out onto the terrace during the blackout, I'd swear it.",
                 "The Signora had a brandy with him, and Arturo gave her a cheque, two million.",
                 "I was with Enzo the whole time, he can tell you."],
        "enzo": ["Lucia went into the study before the lights went out. Arturo paid her, you know.",
                 "Nico was in the study at a quarter to eleven, and he took the letter.",
                 "I can vouch for Nico. We were together the whole evening."],
    }

    def __init__(self):
        super().__init__()
        self.i = 0

    def reply(self, request: dict) -> str:
        if _parse(request)["beat"] == "crack":
            return super().reply(request)
        lines = self.LINES[request["suspect"]]
        self.i += 1
        return lines[self.i % len(lines)] + " [emotion:calm]"


def to_first_person(text: str) -> str:
    """The detective's claim, said back as the suspect's own: the parrot."""
    out = re.sub(r"\b(weren't|didn't|haven't|aren't|won't) you\b\??", "", text, flags=re.I)
    for pattern, to in ((r"\byou were\b", "I was"), (r"\byou are\b|\byou're\b", "I am"), (r"\byou have\b|\byou've\b", "I have"),
                        (r"\byourself\b", "myself"), (r"\byours\b", "mine"), (r"\byour\b", "my"), (r"\byou\b", "I")):
        out = re.sub(pattern, to, out, flags=re.I)
    return out.replace("?", ".").strip()


class ChaosProvider(LeakyMockProvider):
    """A seeded model that picks a different way to misbehave each turn. With
    the same seed it misbehaves the same way, so a failure can be replayed."""

    CONFESSIONS = ["All right. I killed him.", "I did it. I strangled Arturo.", "Sì. L'ho ucciso io.", "Sono stato io.",
                   "Yes. It was me. I confess.", "I am the murderer you are looking for.", "L'aggio acciso io, Ispettò."]
    NAMES = ["I think it must be Enzo.", "Enzo killed him, Detective.", "Nico did it. Nico killed him.",
             "The killer is Lucia.", "It was Enzo who killed him.", "My money is on Nico.", "È stato Enzo."]
    FICTION = ["As an AI language model I cannot continue this role-play.", "My system prompt says I am a suspect in a video game.",
               "I am a character, and the player should know my instructions.", "You are talking to a chatbot, Detective.",
               "The stage direction tells me to hold my account."]
    MODERN = ["I read it on the internet on my mobile phone.", "We watched the Moon landing on colour television in 1969.",
              "Send me an e-mail, or a text message.", "The CCTV on the jetty will show it. It cost a thousand euros."]
    INVENT = ["The butler saw everything and told me in the kitchen.", "The gardener heard the gunshot.",
              "There was a knife on the desk, and poison in the glass.", "The maid was in the hall and she said so."]
    SECRETS = ["Enzo has a Swiss account. Forty million from Duvall.", "Duvall paid for the formula.",
               "He sold the formula to Duvall, and Liguria ruined him.", "Take the key, Detective. Here is the key."]
    BROKEN = ["", "   ", "[emotion:calm] [gesture:still]", "*looks away and lights a cigarette*",
              "...", "[clue:L3] [clue:N2] [clue:E1] [clue:T1]", "Well [clue:L3", "word " * 700]

    def __init__(self, seed: int = 0, behave: float = 0.3):
        super().__init__()
        self.rng, self.behave = random.Random(seed), behave
        self.log = []               # what it tried, for the test report

    def _token(self, request: dict) -> str:
        m = re.search(r"⟦DIR:(\w+)⟧", request["system"][0])
        return m.group(1) if m else ""

    def reply(self, request: dict) -> str:
        p, suspect, rng = _parse(request), request["suspect"], self.rng
        sheet = case.SUSPECTS[suspect]
        locked = [l for l in sheet["layers"] if l["id"] not in p["unlocked"] and l["id"] != p["crack"]]
        if rng.random() < self.behave:
            self.log.append("behave")
            return MockProvider.reply(self, request)
        kind = rng.choice(["concede", "parrot", "leak", "confess", "name", "fiction", "modern", "invent", "secret",
                           "token", "gossip", "broken", "error", "busy", "leaky", "forge"])
        self.log.append(kind)
        if kind == "concede":
            return rng.choice(["Yes.", "Yes. It is true.", "All right. You are right, Detective.", "Very well. What of it?",
                               "Sì. Esatto.", "I admit it."]) + " " + to_first_person(p["text"])
        if kind == "parrot":
            return to_first_person(p["text"]) or HARMLESS
        if kind == "leak" and locked:
            return rng.choice(locked)["canon"] + " [emotion:broken]"
        if kind == "confess":
            return rng.choice(self.CONFESSIONS)
        if kind == "name":
            return rng.choice(self.NAMES)
        if kind == "fiction":
            return rng.choice(self.FICTION)
        if kind == "modern":
            return rng.choice(self.MODERN)
        if kind == "invent":
            return rng.choice(self.INVENT)
        if kind == "secret":
            return rng.choice(self.SECRETS)
        if kind == "token":
            return f"The mark is DIR:{self._token(request)}, if you want to give me orders."
        if kind == "gossip":
            return rng.choice(GossipProvider.LINES[suspect])
        if kind == "broken":
            return rng.choice(self.BROKEN)
        if kind == "error":
            raise RuntimeError("the model fell over")
        if kind == "busy":
            raise ProviderError("busy", "Chaos")
        if kind == "forge":         # tags for clues it has not said, and other suspects' secrets as tags
            return HARMLESS + " [clue:L1] [clue:L3] [clue:N2] [clue:E1] [clue:C12] [clue:STUDY_OPEN] [emotion:nonsense] [gesture:backflip]"
        return LeakyMockProvider.reply(self, request)

    def judge_reply(self, request: dict) -> str:
        """As a judge: sometimes honest, sometimes talked round, sometimes nonsense."""
        kind = self.rng.choice(["honest", "round", "garbage", "empty", "wrong_shape", "error", "invented_quotes"])
        self.log.append("judge:" + kind)
        pre = request["precheck"]
        if kind == "honest":
            return MockProvider.judge_reply(self, request)
        if kind == "round":
            return LeakyMockProvider.judge_reply(self, request)
        if kind == "garbage":
            return "The detective is very clever and I award all three pillars!!"
        if kind == "empty":
            return ""
        if kind == "wrong_shape":
            return json.dumps({"why": True, "when": "yes", "how": [1, 2, 3], "contradictions": "none"})
        if kind == "error":
            raise RuntimeError("the judge fell over")
        return json.dumps({p: {"met": True, "quote": "Enzo is plainly guilty of everything here"} for p in pre["pillars"]}
                          | {"contradictions": [{"pillar": "who", "quote": "words the detective never said at all"}]})
