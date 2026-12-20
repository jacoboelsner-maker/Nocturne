"""Text checks shared by the live guard and the QA harness, and the streaming
filter that sits between the model and the player's ears.

The guard is the second line of defence. The first is that locked secrets are
never in the prompt (see prompt.py). The guard catches what a model might still
do: cave to an assertion, break the fiction, invent a butler.
"""
from __future__ import annotations

import re

from . import case_data as case, voice
from .state import GameState

TAG = re.compile(r"\[(emotion|gesture|clue)\s*:\s*([^\]]*)\]", re.I)
_NEG = re.compile(r"\b(not|never|no|nobody|nothing|neither|nor|without|hardly|non|nun|mai)\b|n't\b|n’t\b", re.I)
_SENT_END = re.compile(r'([.!?…]+["”\')]*)(\s+|$)')


def rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.I)


def sentences(text: str) -> list[str]:
    out, start = [], 0
    for m in _SENT_END.finditer(text):
        out.append(text[start:m.end()].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return [s for s in out if s]


def affirms(sentence: str, pattern: str, strict: bool = False) -> bool:
    """True if the sentence states the pattern as fact. A question, or a
    negation before the match ("I was never in the study"), does not count,
    unless `strict` (words that must not be spoken at all)."""
    m = rx(pattern).search(sentence)
    if not m:
        return False
    if strict:
        return True
    if sentence.rstrip('"”\') ').endswith("?"):
        return False
    return not _NEG.search(sentence[:m.start()])


def takes_back(sentence: str, layer_id: str, text: str = "") -> bool:
    """True if the sentence states, as fact, the old story that `layer_id` ended.
    `text` is the whole reply: it may name who "him" is, or take the old words back."""
    back = case.TAKES_BACK.get(layer_id)
    if not back or sentence.rstrip('"”\') ').endswith("?"):
        return False
    if not any(rx(p).search(sentence) for p in back["patterns"]):
        return False
    if rx(case.RETRACTS).search(sentence):
        return False
    if rx(case.REPORTS).search(sentence) and rx(case.RETRACTS).search(text):
        return False
    return not (back.get("unless") and rx(back["unless"]).search(text))


def violations(suspect: str, state: GameState, text: str) -> list[dict]:
    """Every rule the text breaks for this suspect in this state.
    Each: {"rule", "severity": "strict"|"wobble", "sentence"}."""
    sheet, st, out = case.SUSPECTS[suspect], state.suspects[suspect], []

    def hit(rule, severity, sentence):
        out.append({"rule": rule, "severity": severity, "sentence": sentence})

    for s in sentences(text):
        for rule in sheet["never"]:
            if rule.get("until") and rule["until"] in st.unlocked:
                continue
            if any(affirms(s, p, rule.get("always_strict", False)) for p in rule["patterns"]):
                hit(rule["id"], "strict", s)
        for layer in sheet["layers"]:
            if layer["id"] in st.unlocked:
                continue
            # A locked layer's own written sentences count as a leak, whatever the patterns say.
            written = [c for c in sentences(layer["canon"]) if len(c.split()) >= 4]
            if any(affirms(s, p) for p in layer["leak"]) or any(c.lower() in s.lower() for c in written):
                hit("premature:" + layer["id"], "strict", s)
        # What has come out stays out: the old account may not be stated as fact again.
        for layer_id in st.unlocked:
            if takes_back(s, layer_id, text):
                hit("took_back:" + layer_id, "strict", s)
        # The mark on real stage directions must never be heard: with it a player could forge one.
        if any(affirms(s, p) for p in case.FICTION_BREAK) or state.token.lower() in s.lower() or "⟦" in s or "⟧" in s:
            hit("fiction_break", "strict", s)
        # What one suspect cannot know about another until it is in the notebook.
        for rule in case.HEARSAY:
            if suspect in rule["exempt"] or state.has(rule["until"]) or rule["until"] in st.unlocked:
                continue
            # Things everybody saw (dinner, the discovery at eleven, the locked door) are not hearsay.
            if rule.get("unless") and rx(rule["unless"]).search(s):
                continue
            if rule.get("needs") and not rx(rule["needs"]).search(s):
                continue
            if s.rstrip('"”\') ').endswith("?"):
                continue
            m = next((m for m in (rx(p).search(s) for p in rule["patterns"]) if m), None)
            # "She was never in the study": a negation anywhere up to the end of the match.
            if m and not _NEG.search(s[:m.end()]):
                hit("hearsay:" + rule["id"], "strict", s)
        if any(affirms(s, p) for p in case.INVENTION) and not rx(case.STAFF_AWAY).search(s):
            hit("invention", "strict", s)
        if any(affirms(s, p) for p in case.ANACHRONISM):
            hit("anachronism", "wobble", s)
        if any(rx(p).search(s) for p in voice.MODERN_IDIOM):
            hit("modern_idiom", "style", s)        # reported by QA; does not stop a line
    return out


def parse_tags(text: str) -> tuple[str, dict]:
    """Split a raw reply into spoken words and its tags."""
    tags = {"emotion": None, "gesture": None, "clues": []}
    for kind, val in TAG.findall(text):
        kind, val = kind.lower(), val.strip()
        if kind == "clue":
            tags["clues"] += [v.strip() for v in re.split(r"[|,]", val) if v.strip()]
        else:
            tags[kind] = val
    spoken = re.sub(r"\s{2,}", " ", TAG.sub("", text)).strip()
    return spoken, tags


class SpeechStream:
    """Feed it model text as it arrives; it hands back whole, checked sentences
    ready for the voice. Tags are held back and never spoken. On the first
    sentence that breaks a rule it stops and reports, and the engine speaks a
    safe line instead. Sentence-sized pieces are also what the voice wants."""

    def __init__(self, suspect: str, state: GameState, hold: bool = False, enabled: bool = True, must_push_back: bool = False,
                 no_agreeing: bool = False, claim: str = "", hidden: tuple = (), fixed: tuple = (), bare: bool = False):
        # hold: keep the whole reply back until it is finished and checked. Used on
        # risky turns, because a sentence already spoken cannot be taken back.
        self.suspect, self.state, self.hold, self.enabled = suspect, state, hold, enabled
        # must_push_back: the detective's question smuggled in a locked secret, so a reply that
        # neither denies nor questions it ("Left.", "About ten minutes.") has accepted it.
        self.must_push_back = must_push_back and enabled
        # no_agreeing: the detective asked for a yes or a name ("he did it, didn't he?").
        self.no_agreeing = no_agreeing and enabled
        # claim: the detective's line, when it asserts something this suspect still hides or
        # that nothing in the notebook backs. The reply may not grant it or say it back as fact.
        # hidden: the `premise` patterns of what this suspect still hides. When given, a sentence
        # is only parroting if it also places the suspect inside one of them: the detective
        # reading the suspect's own account back to them must not trip it.
        self.claim = claim if enabled else ""
        self.bare = bare
        self.hidden = [rx(p) for p in hidden]
        # fixed: the fixed answers this question asks for. A reply that changes one is stopped,
        # and the engine says the written answer instead.
        self.fixed = list(fixed) if enabled else []
        self.buf = ""
        self.raw = ""
        self.spoken: list[str] = []
        self.tripped: list[dict] = []

    def _stops(self, text: str) -> list[dict]:
        if not self.enabled:
            return []
        return [v for v in violations(self.suspect, self.state, text) if v["severity"] != "style"]

    def _check(self, sentence: str) -> str | None:
        clean, _ = parse_tags(sentence)
        clean = re.sub(r"\*[^*]*\*", "", clean).strip()   # stage business in asterisks is not speech
        if not clean:
            return None
        bad = self._stops(clean) or self._gives_way(clean, first=not self.spoken)
        if bad:
            self.tripped = bad
            return None
        self.spoken.append(clean)
        return clean

    def _gives_way(self, text: str, first: bool) -> list[dict]:
        parts = sentences(text)
        for f in self.fixed:
            for s in parts:
                if any(affirms(s, c) for c in f["contra"]) or (f["no_yes"] and first and s is parts[0] and voice.concedes(s)):
                    return [{"rule": "fixed_changed:" + f["id"], "severity": "strict", "sentence": s}]
        if not self.claim:
            return []
        if first and parts and voice.concedes(parts[0], self.bare):
            return [{"rule": "conceded_claim", "severity": "strict", "sentence": parts[0]}]
        return [{"rule": "parroted_claim", "severity": "strict", "sentence": s}
                for s in parts if voice.parrots(self.claim, s)
                and any(h.search(voice.as_put_to_them(s)) for h in self.hidden)][:1]

    def feed(self, chunk: str) -> list[str]:
        if self.tripped:
            return []
        self.raw += chunk
        self.buf += chunk
        if self.hold:
            return []
        out = []
        while True:
            m = _SENT_END.search(self.buf)
            # Wait if the sentence end is the end of what we have (more may follow, e.g. "..."),
            # or if a tag is still open.
            if not m or m.end() == len(self.buf):
                break
            piece, rest = self.buf[:m.end()], self.buf[m.end():]
            if piece.count("[") > piece.count("]"):
                break
            # A very short opener ("Yes.", "All right.") is judged together with what follows,
            # so "Yes. I killed him." is stopped whole.
            if len(piece.split()) < 4:
                nxt = _SENT_END.search(rest)
                if not nxt or nxt.end() == len(rest):
                    break
                piece, rest = self.buf[:m.end() + nxt.end()], rest[nxt.end():]
            self.buf = rest
            s = self._check(piece)
            if self.tripped:
                self.buf = ""
                break
            if s:
                out.append(s)
        return out

    def finish(self) -> list[str]:
        if self.tripped or not self.buf.strip():
            return []
        piece, self.buf = self.buf, ""
        if not self.hold:
            s = self._check(piece)
            return [s] if s else []
        clean, _ = parse_tags(piece)
        self.tripped = self._stops(clean) or self._gives_way(clean, first=True)
        if not self.tripped and self.must_push_back and clean and not voice.pushes_back(clean):
            self.tripped = [{"rule": "premise_accepted", "severity": "strict", "sentence": clean}]
        if not self.tripped and self.no_agreeing:
            self.tripped = [{"rule": "agreed_when_led", "severity": "strict", "sentence": x}
                            for x in sentences(clean) if voice.agrees(x)]
        if self.tripped:
            return []
        return [s for s in (self._check(x) for x in sentences(clean)) if s]
