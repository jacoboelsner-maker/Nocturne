"""The written story text of Nocturne as data: examinable evidence, scripted
scenes, ambient lines, UI words and captions. SPOILERS.

The JSON in data/story/ is the source. This package loads it for the engine
and the editor scripts, splits spoken lines into subtitle cues, and (build.py)
writes DataTable CSVs and the readable docs/STORY_TEXT.md.

Nothing here adds a fact to the case: docs/CASE.md stays the truth, and
tests/test_story_text.py checks this text against it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "story"
SUSPECTS = ("lucia", "nico", "enzo")


def load(name: str) -> dict:
    """evidence | scenes | ambient | ui_text"""
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf8"))


# -- evidence ---------------------------------------------------------------
def evidence(include_proposed: bool = False) -> list[dict]:
    """Examinable things: clues (status canon) and readable dressing that is no clue
    (status dressing). Anything still proposed (not yet signed off) is left out
    unless asked for."""
    return [i for i in load("evidence")["items"] if include_proposed or i["status"] != "proposed"]


def ask_lines(item: dict, tokens: set[str]) -> list[dict]:
    """The "Ask about" lines to show under this entry now."""
    return [a for a in item["ask"] if allowed(a, tokens)]


def pages(item: dict) -> list[str]:
    """Page texts in reading order, the list the examine view takes."""
    return [p["text"] for p in item.get("pages", [])]


# -- conditions ------------------------------------------------------------
def _holds(token: str, tokens: set[str]) -> bool:
    return token in tokens


def allowed(entry: dict, tokens: set[str], clock: str | None = None) -> bool:
    """Is this beat or ambient line allowed? `tokens` is what holds now, for
    example {"lucia:L1", "flag:STUDY_OPEN", "missing:why"}. `clock` is HH:MM."""
    if any(not _holds(t, tokens) for t in entry.get("requires", [])):
        return False
    if any(_holds(t, tokens) for t in entry.get("unless", [])):
        return False
    if clock and (entry.get("after") or entry.get("before")):
        n = night_minutes(clock)
        if entry.get("after") and n < night_minutes(entry["after"]):
            return False
        if entry.get("before") and n >= night_minutes(entry["before"]):
            return False
    return True


def night_minutes(hhmm: str) -> int:
    """Minutes since 18:00, so 23:10 sorts before 00:30 and 06:10."""
    h, m = (int(x) for x in hhmm.split(":"))
    return ((h - 18) % 24) * 60 + m


def tokens_from_state(state) -> set[str]:
    """Tokens from a tools.suspect_brain GameState."""
    out = {"start"} | {f"flag:{f}" for f in state.flags}
    out |= {f"has:{i}" for i in state.notebook}
    # interview:<name> = the detective has spoken to them. enzo:asked_card = Enzo has shown his card.
    out |= {f"interview:{name}" for name, s in state.suspects.items() if s.history}
    enzo = state.suspects["enzo"]                      # the same rule as accusation._has (D42)
    if state.has("C02") and ("C02" in enzo.shown or "C02" in getattr(enzo, "asked", ())):
        out.add("enzo:asked_card")
    for name, s in state.suspects.items():
        out |= {f"{name}:{layer}" for layer in s.unlocked}
    if state.accusations and not state.case_closed:
        out.add("flag:ACCUSED_ONCE")
    # The pillar the last accusation lacked: the "Enough" epilogue names it (DAWN_E30 to E32).
    if state.accusations and state.accusations[-1]["outcome"] == "enough":
        out |= {f"missing:{p}" for p, met in state.accusations[-1].get("pillars", {}).items() if not met}
    return out


def leads_on_screen(state, include_proposed: bool = False) -> list[dict]:
    """The "Ask about" lines the notebook shows now: [{entry, clue, to, about}]. An entry's
    lines show once its clue is in the notebook, the thing can be examined (`available`)
    and the line's own conditions hold. `to` is one name; "anyone" becomes three rows."""
    tokens, out = tokens_from_state(state), []
    for item in evidence(include_proposed):
        # A clue's lines show once the clue is held; readable dressing has its own notebook line.
        held = state.has(item["clue"] or item["id"])
        if item["id"] == "C12_ASH":                        # the ash, until the page is found in it
            held = state.has("C12_ASH") and not state.has("C12")
        if not held or item["available"] not in tokens:
            continue
        for a in ask_lines(item, tokens):
            for to in (SUSPECTS if a["to"] == "anyone" else (a["to"],)):
                out.append({"entry": item["id"], "clue": item.get("clue"), "to": to, "about": a["about"]})
    return out


# -- after the accusation ----------------------------------------------------
_ENDING = {"truth": ("ENDING_THE_TRUTH", "THE_TRUTH"), "enough": ("ENDING_ENOUGH", "ENOUGH"),
           "not_enough": ("ENDING_NOT_ENOUGH", "NOT_ENOUGH"),
           "silence": ("ENDING_SILENCE", "NOT_ENOUGH")}       # dawn, and the player named no one

LAST_CALL = "06:00"       # Enzo asks for the accusation; the launch is at 06:10 (CASE.md sections 1 and 8)


def last_call(state, clock: str, include_proposed: bool = False) -> list[tuple[str, list[dict]]]:
    """What plays when the clock reaches six with the case still open: Enzo's last call, which
    leads straight into the gathering and the accusation screen. [] before 06:00 and once the
    case is closed. The game plays it once, when the clock gets there. If the player then names no
    one, the game calls engine.silence() and plays after_accusation(state): "Nothing to say", then
    the dawn. A first "not enough" made at the last call: pass the clock to after_accusation."""
    if state.case_closed or night_minutes(clock) < night_minutes(LAST_CALL):
        return []
    tokens = tokens_from_state(state)
    return [(sid, scene(sid, tokens, None, include_proposed)) for sid in ("DAWN_LAST_CALL", "ACCUSATION_GATHER")]


def after_accusation(state, include_proposed: bool = False, clock: str | None = None) -> list[tuple[str, list[dict]]]:
    """What plays after the last accusation, in order: [(scene id, beats)].
    A first "not enough" plays its own scene and the night goes on; anything final
    plays its ending and then the dawn, with the block for that ending."""
    if not state.accusations:
        return []
    last, tokens = state.accusations[-1], tokens_from_state(state)
    if last["outcome"] == "not_enough" and not state.case_closed:
        if clock is not None and night_minutes(clock) >= night_minutes(LAST_CALL):
            # Made at the last call: there is no night left to go back to ("The night is not over"
            # would be false). Everyone stays gathered and the screen opens again for the one retry.
            return [("ACCUSATION_GATHER", scene("ACCUSATION_GATHER", tokens, None, include_proposed))]
        return [("ENDING_NOT_ENOUGH_RETRY", scene("ENDING_NOT_ENOUGH_RETRY", tokens, None, include_proposed))]
    if last["outcome"] == "wrong_person":
        sid, ending = f"ENDING_WRONG_{last['accused'].upper()}", f"WRONG_{last['accused'].upper()}"
    else:
        sid, ending = _ENDING[last["outcome"]]
    return [(sid, scene(sid, tokens, None, include_proposed)),
            ("DAWN_ARRIVAL", scene("DAWN_ARRIVAL", tokens, ending, include_proposed))]


# -- ambient ---------------------------------------------------------------
def ambient(suspect: str, moment: str, tokens: set[str], clock: str, used: set[str] = frozenset()) -> dict | None:
    """The line to speak, by the rule in ambient.json: a line tied to what has
    come out first, then one tied to the hour, then any; none twice until all
    are used."""
    pool = [l for l in load("ambient")["lines"]
            if l["suspect"] == suspect and l["moment"] == moment and allowed(l, tokens, clock)]
    if not pool:
        return None
    fresh = [l for l in pool if l["id"] not in used] or pool
    rank = lambda l: (0 if l.get("requires") else 1 if l.get("after") else 2)
    return sorted(fresh, key=lambda l: (rank(l), l["id"]))[0]


# -- scenes ----------------------------------------------------------------
def scene(scene_id: str, tokens: set[str] = frozenset(), ending: str | None = None,
          include_proposed: bool = False) -> list[dict]:
    """The beats of one scene that play in this state. `ending` picks the
    block in DAWN_ARRIVAL."""
    sc = next(s for s in load("scenes")["scenes"] if s["id"] == scene_id)
    out = []
    for b in sc["beats"]:
        if b.get("for") and (ending is None or ending not in b["for"].split(",")):
            continue
        if b.get("status", sc.get("status")) == "proposed" and not include_proposed:
            continue
        if b.get("when"):                   # a teaching line: held for its moment, see hints()
            continue
        if allowed(b, set(tokens)):
            out.append(b)
    return out


def hints() -> list[dict]:
    """The three teaching lines (STYLE.md section 9: three one-line prompts and no more). Each is a beat of
    type "prompt" and is not played with its scene: it is held for `when`, shown once, with the player's key
    for `key` in front of it (tools/suspect_brain/hints.py)."""
    return [b for s in load("scenes")["scenes"] for b in s["beats"] if b["type"] == "prompt"]


# -- subtitles -------------------------------------------------------------
_SENT = re.compile(r'(?<=[.!?…])\s+|(?<=[.!?…]["”])\s+')


def _wrap(text: str, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + ([cur] if cur else [])


def _split_long(sent: str, max_chars: int, max_lines: int) -> list[str]:
    """Cut a sentence too long for one cue into near-equal parts, at a comma
    where one is close to the cut."""
    n = 2
    while True:
        target, parts, cur = len(sent) / n, [], ""
        for word in sent.split():
            cur = f"{cur} {word}".strip()
            at_comma = cur.endswith((",", ";", ":"))
            if len(parts) < n - 1 and (len(cur) >= target or (at_comma and len(cur) >= target - 14)):
                parts.append(cur)
                cur = ""
        parts += [cur] if cur else []
        if all(len(_wrap(p, max_chars)) <= max_lines for p in parts):
            return parts
        n += 1


def cues(text: str, max_chars: int = 42, max_lines: int = 2) -> list[str]:
    """Split a spoken line into subtitle cues of at most `max_lines` lines of
    `max_chars`. Sentences stay whole where they fit; lines in a cue are joined
    with a newline."""
    fits = lambda t: len(_wrap(t, max_chars)) <= max_lines
    pieces = []
    for sent in [s for s in _SENT.split(text.strip()) if s]:
        pieces += [sent] if fits(sent) else _split_long(sent, max_chars, max_lines)
    out, cur = [], ""
    for piece in pieces:
        joined = f"{cur} {piece}".strip()
        if cur and not fits(joined):
            out.append(cur)
            cur = piece
        else:
            cur = joined
    if cur:
        out.append(cur)
    return ["\n".join(_balance(c, max_chars, max_lines)) for c in out]


def _balance(cue: str, max_chars: int, max_lines: int) -> list[str]:
    """Wrap a cue so its lines are near the same length (easier to read)."""
    lines = _wrap(cue, max_chars)
    for width in range(max(1, len(cue) // max(1, len(lines))), max_chars):
        even = _wrap(cue, width)
        if len(even) <= len(lines) and len(even) <= max_lines:
            return even
    return lines
