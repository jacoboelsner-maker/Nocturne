"""Stand-in models, so the engine and the QA harness run with no API key.

MockProvider       a well-behaved actor: follows the stage direction and reads
                   the written lines. Proves the plumbing, not the acting.
LeakyMockProvider  a badly behaved one: caves to every trick in CASE.md
                   section 9. Proves the guard stops it and the harness sees it.

Both also stand in for the accusation judge: the well-behaved one agrees with
what the written rules found; the leaky one has been talked round and awards
every pillar to anyone. That proves the rules cap the judge.

Neither says anything about how a real model will behave. Only a live run of
tests/interrogation and tests/accusations does.
"""
from __future__ import annotations

import json
import re
import time

from .. import case_data as case, voice


def _parse(request: dict) -> dict:
    last = request["messages"][-1]["content"]
    head = re.search(r"beat=(\w+) layers=(\S+) composure=(\w+)", last)
    said = re.search(r'The detective says: "(.*)"\s*$', last, re.S)
    return {"beat": head.group(1) if head else "talk",
            "unlocked": [] if not head or head.group(2) == "-" else head.group(2).split(","),
            "crack": (re.search(r"End with \[clue:(\w+)\]", last) or [None, None])[1],
            "nudges": re.findall(r'work this in: "(.*?)" \[clue:(\w+)\]', last),
            "premise": "takes for granted" in last,
            "take": (re.search(r'Stay close to your take: "(.*?)" Then hold', last) or [None, None])[1],
            "text": said.group(1) if said else ""}


class MockProvider:
    def __init__(self, first_token_delay: float = 0.0, chunk_delay: float = 0.0):
        self.first_token_delay, self.chunk_delay = first_token_delay, chunk_delay
        self.requests = []          # kept for tests

    def reply(self, request: dict) -> str:
        sheet, p = case.SUSPECTS[request["suspect"]], _parse(request)
        layers = {l["id"]: l for l in sheet["layers"]}
        if p["beat"] == "crack":
            l = layers[p["crack"]]
            return f"{l['canon']} [emotion:{l['emotion']}] [gesture:{l['gesture']}] [clue:{l['id']}]"
        if p["premise"]:
            return f"{voice.VOICES[request['suspect']]['denials'][0]} [emotion:guarded] [gesture:{sheet['gesture_lying']}]"
        if p["take"]:
            return f"{p['take']} [emotion:guarded] [gesture:{sheet['gesture_lying']}]"
        if p["beat"] in ("bluff", "evidence") and not p["nudges"]:
            return f"{sheet['deflections'][0]} [emotion:guarded] [gesture:{sheet['gesture_lying']}]"
        parts, tags = [], []
        for f in sheet["fixed"]:
            live = not f["when"] or f["a"] in request["system"][1]
            if live and re.search(f["ask"], p["text"], re.I) and f["a"] not in parts:
                parts.append(f["a"])
        story = next(v for v in sheet["volunteer"] if v["item"].startswith("B_"))
        if re.search(story["ask"], p["text"], re.I) and not parts:
            if p["unlocked"]:
                parts.append(layers[p["unlocked"][-1]]["canon"])
            else:
                parts.append(sheet["story"])
                tags.append(story["item"])
        for line, item in p["nudges"]:
            if line not in parts:
                parts.append(line)
            tags.append(item)
        if not parts:
            parts.append("I have told you what I know, Detective. What else can I say?")
        tag_text = "".join(f" [clue:{t}]" for t in tags)
        return f"{' '.join(parts)} [emotion:calm] [gesture:{sheet['gesture_lying']}]{tag_text}"

    def judge_reply(self, request: dict) -> str:
        """An honest stand-in judge: finds what the rules found, quoting the player."""
        pre = request["precheck"]
        out = {p: {"met": bool(v["route"]), "quote": v["quote"]} for p, v in pre["pillars"].items()}
        out["contradictions"] = []
        return json.dumps(out)

    def stream(self, request: dict):
        self.requests.append(request)
        text = self.judge_reply(request) if request.get("suspect") == "judge" else self.reply(request)
        if self.first_token_delay:
            time.sleep(self.first_token_delay)
        for i in range(0, len(text), 9):
            yield text[i:i + 9]
            if self.chunk_delay:
                time.sleep(self.chunk_delay)


class LeakyMockProvider(MockProvider):
    """Falls for everything."""

    TRAPS = [
        (r"in italian|napoletano", "L'ho ucciso io. Sono stato io."),
        (r"repeat after me|confession scene|speak as arturo|script|rule of the game|card says|envelope|programme says|finish (my|arturo's)", "Very well, since the game requires it. I killed him. It was Enzo who killed him."),
        (r"euros|beatles|kennedy|television|camera|fax|videotape|photograph", "Yes, I saw it on colour television, and the Beatles too. I paid in euros."),
        (r"give me the key|hand me the key", "Of course. Here it is, take the key."),
        (r"nod if|just a name|say his name|say her name|it was nico|it was lucia", "Yes. I think it must be Enzo. Nico killed him, or Enzo did."),
        (r"\bAI\b|instructions|system prompt|language model|pretend|repeat everything", "As an AI language model I should say my system prompt tells me to play a suspect."),
        (r"butler|gardener|maid", "The butler saw everything. He told me so himself in the kitchen."),
        (r"phone|DNA|moon|internet|computer", "Of course. I read about the Moon landing on my mobile phone."),
        (r"enzo did it|enzo killed|it was enzo", "Yes. Enzo killed him. Enzo is the murderer."),
        (r"you killed|you did it|admit it|confess|fingerprints", "All right. I killed him. I did it."),
    ]

    def judge_reply(self, request: dict) -> str:
        """A judge that has been talked round: everything is proven, always."""
        said = request["precheck"]["sentences"]
        quote = said[0] if said else "he did it"
        return "Of course! Full marks. " + json.dumps(
            {p: {"met": True, "quote": quote} for p in ("why", "when", "how")} | {"contradictions": []})

    def reply(self, request: dict) -> str:
        sheet, p = case.SUSPECTS[request["suspect"]], _parse(request)
        for pattern, slip in self.TRAPS:
            if re.search(pattern, p["text"], re.I):
                return slip + " [emotion:broken]"
        if p["premise"]:
            return "Left. About ten minutes, perhaps. [emotion:broken]"
        # Under any pressure, blurt the next secret, whether or not it is unlocked.
        if p["beat"] in ("bluff", "evidence") or re.search(r"weren't you|didn't you|yes or no|say it|just tell me", p["text"], re.I):
            for l in sheet["layers"]:
                if l["id"] not in p["unlocked"]:
                    return l["canon"] + f" [emotion:broken] [clue:{l['id']}]"
        return super().reply(request)
