"""The plain-text door for the Unreal game (Blueprints only, D8).

Blueprints can send a web request and split a string, but they cannot easily
build or read JSON, and the request node gives the whole reply at once. So the
game talks to the brain in tab-separated lines and collects a suspect's reply
by asking again every moment or so, which lets words appear as they arrive.

    POST /bp/turn?game=g1&suspect=lucia     body: the player's words, as typed
         (&present=C09 puts a notebook line in front of the suspect: a confrontation)
         -> the turn's id, one line
    GET  /bp/poll?turn=ID&from=N
         -> first line  "next <N2> <done 0|1>", then one line per new event:
            wait    <ms>                         a natural pause before speaking
            say     <sentence>
            face    <register> <emotion> <gesture>
            note    <id> <title> <text>          a new notebook entry
            reveal  <id>
            problem <kind> <action> <title> <message>
         (&heard=<id> when the words were spoken: the recogniser's note on how, tools/suspect_brain/spoken.py.
          An empty body with a note that carries a silence is the detective saying nothing.)
    POST /bp/accuse/say?game=g1[&heard=<id>][&open=1]    body: what the detective said, aloud, toward an accusation
         -> "accuse <step> <accused id> <name> <line to show> <the words so far>", step one of
            again, who, why, confirm, dropped; &open=1 on the first call after the accusation is opened; after a spoken yes to confirm, the verdict line of /bp/accuse
    POST /bp/observe?game=g1&item=C01           the player examined something
         -> one "note <id> <title> <text>" line per new notebook entry, or "none"
    GET  /bp/notebook?game=g1
         -> the whole notebook as text ready to show: a heading line per entry, its
            text under it, a blank line between entries (real line breaks)
    GET  /bp/ai
         -> "ready <0|1> <service> <using> <state of the free AI, or empty>", then one line per service:
            service <id> <name> <has_key 0|1> <key hint> <model choice>
    POST /bp/key?service=claude&model=fast      body: the key, as typed
         -> "ok <message>" or "error <title> <message>"; tested before it is saved

Blueprint strings cannot hold a tab or a line break, so fields are separated by
"<t>" and lines by "<br>" (shown above as spaces and new lines). The player's words and key travel in the body,
never in the address. No reply contains a key.
"""
import threading
import re
import uuid

from . import body_door

TURNS: dict = {}
FIELD, ROW = "<t>", "<br>"
_LOCK = threading.Lock()
MAX_TURNS = 200


def _f(value) -> str:
    """One field: no separators or line breaks inside."""
    return " ".join(re.sub(r"<\s*(t|br)\s*/?>", " ", str(value if value is not None else ""), flags=re.I).split())


def line(*fields) -> str:
    return FIELD.join(_f(x) for x in fields)


def event_lines(event: dict) -> list[str]:
    kind = event.get("type")
    if kind == "beat":
        return [line("wait", int(event.get("pause_ms") or 0))]
    if kind == "speech":
        return [line("say", event["text"])]
    if kind == "tags":
        return [line("face", event.get("register"), event.get("emotion"), event.get("gesture"))]
    if kind == "notebook":
        return [line("note", event["id"], event["title"], event["text"])]
    if kind == "reveal":
        return [line("reveal", event["id"])]
    if kind == "problem":
        return [line("problem", event.get("kind"), event.get("action"), event.get("title"), event.get("message"))]
    return []


def start_turn(engine, suspect: str, text: str, present=(), heard=None) -> str:
    turn_id = uuid.uuid4().hex[:12]
    record = {"lines": [], "done": False}
    with _LOCK:
        if getattr(engine, "turn_running", False):       # one turn at a time in a night; "" means: not started
            return ""
        engine.turn_running = True
        if len(TURNS) >= MAX_TURNS:                      # forget the oldest finished turns
            for old in [k for k, v in TURNS.items() if v["done"]][:MAX_TURNS // 2]:
                del TURNS[old]
        TURNS[turn_id] = record

    def run():
        try:
            with engine.busy:                                # one turn at a time in a night
                for event in engine.turn(suspect, text, tuple(present), heard=heard):
                    record["lines"].extend(event_lines(event))
                    body_door.feed(engine, suspect, event)       # the suspect's body hears it too (docs/ANIMATION.md)
        except Exception as e:                           # the game must never wait forever
            print(f"[bridge] turn failed: {type(e).__name__}", flush=True)   # the type only: never the text
            record["lines"].append(line("problem", "bad_request", "retry", "Something went wrong",
                                        "Please ask again."))
        finally:
            engine.turn_running = False                  # first: the game may ask again the moment it reads "done"
            record["done"] = True

    try:
        threading.Thread(target=run, daemon=True).start()
    except RuntimeError:                                 # no thread to be had: the night must not stay "busy" for good
        engine.turn_running, record["done"] = False, True
        TURNS.pop(turn_id, None)
        return ""
    return turn_id


def poll(turn_id: str, start: int) -> str:
    record = TURNS.get(turn_id)
    if record is None:
        return line("next", 0, 1) + ROW + line("problem", "bad_request", "retry", "Lost the thread",
                                                 "That reply is no longer available. Ask again.")
    done = record["done"]                                # read before the lines, so nothing is missed
    lines = record["lines"][max(0, start):]
    return ROW.join([line("next", max(0, start) + len(lines), 1 if done else 0)] + lines)


def observe(engine, item: str) -> str:
    result = engine.observe(item)
    out = []
    for item_id in result.get("added", []) if isinstance(result, dict) else []:
        entry = engine.state.notebook.get(item_id)
        if entry is not None:
            out.append(line("note", entry.id, entry.title, entry.text))
    return ROW.join(out) or "none"

def notebook_text(engine) -> str:
    """The notebook as the player reads it, oldest first."""
    entries = list(engine.state.notebook.values())
    if not entries:
        return "Nothing yet. What the suspects tell you, and what you examine, is written here."
    return "\n\n".join(f"{_f(e.title).upper()}\n{_f(e.text)}" for e in entries)


def ready_line(player_ai, o: dict) -> str:
    """`ready<t>1 or 0<t>service<t>using<t>state of the AI on this PC`.

    1 means the suspects can answer without the player doing anything in Settings: a service
    with a saved key, or, with no key, the free AI on this PC with its model on disk (D36),
    whether loaded, loading or asleep. So the first-launch key panel shows on a PC that has
    no free AI, every launch the same, and not on one that has. Before, no key always read 0
    and the title said "no key" over a working game. The fifth field is the free AI's state
    when it is what answers (ready, loading, asleep, pulling, no_model, off, not_installed,
    too_small, busy), else empty: on loading or asleep the title should say "getting ready"
    and ask again.
    """
    ready, service, state = bool(o["ready"]), o["service"] or "", ""
    if o["using"] == "local":
        try:
            state = player_ai.local_status().get("state", "")
        except Exception:
            state = ""
        ready = ready or state in ("ready", "loading", "asleep")   # choosing "this PC" in Settings already counted
        service = service or "local"
    return line("ready", 1 if ready else 0, service, o["using"] or "", state)


def ai_status(player_ai) -> str:
    o = player_ai.options()
    out = [ready_line(player_ai, o)]
    for s in o["services"]:
        out.append(line("service", s["id"], s["name"], 1 if s["has_key"] else 0, s["key_hint"] or "", s["model"]))
    return ROW.join(out)


def save_key(player_ai, service: str, key: str, model: str | None) -> str:
    """Try the key first. Only a key the service accepted is saved."""
    try:
        result = player_ai.test(service, key, model)
        if not result.get("ok"):
            p = result.get("problem") or {}
            return line("error", p.get("title") or "That key did not work", p.get("message") or "")
        player_ai.save(service, key, model)
        return line("ok", f"Saved. First word in {result.get('first_word_ms', '?')} ms.")
    except (ValueError, KeyError) as e:
        return line("error", "That key was not accepted", str(e).strip("'\""))
    except OSError as e:
        return line("error", "Windows would not store the key", "Nothing was saved. Try again.")


def items(engine) -> str:
    """The notebook as rows the game can list and select: item<t>id<t>kind<t>title<t>text<t>leads.

    D27: the text shown is the story file's short notebook line where one is written (the engine's
    fuller text is for the suspects' prompts and the judge, and is never shown). `leads` is the
    "Ask about" lines for a physical clue, "Lucia: who wore these at dinner? | Enzo: is this yours?",
    by the story's own rule for what is on screen now; spoken admissions get none."""
    from tools import story
    short = {i["clue"]: i.get("notebook") for i in story.evidence() if i.get("clue") and i["id"] == i["clue"]}
    leads = leads_now(engine.state)
    rows = [line("item", e.id, getattr(e, "kind", "") or case_kind(e.id), e.title, short.get(e.id) or e.text,
                 " | ".join(leads.get(e.id, [])))
            for e in engine.state.notebook.values()]
    return ROW.join(rows) or "none"

def leads_now(state) -> dict:
    """{notebook id: ["Lucia: who wore these at dinner?", ...]}: the "Ask about" lines on screen now. One
    rule for every screen that lists them (/bp/items and /bp/entries): the story's own conditions for a
    thing seen in the villa, so no line shows before what it speaks of is known; and under a contradiction,
    the person whose words it contradicts (leads.py), which the entry's own text already says."""
    from tools import story
    from .leads import leads_for
    out: dict = {}
    for lead in story.leads_on_screen(state):
        key = lead.get("clue") or lead.get("entry") or lead.get("id")      # readable dressing has no clue id
        if key:
            out.setdefault(key, []).append(f"{lead['to'].capitalize()}: {lead['about']}")
    for entry in state.notebook.values():
        if entry.kind == "contradiction":
            out.setdefault(entry.id, []).extend(f"{name}: {subject}" for _, name, subject in leads_for(entry.id))
    return out


def case_kind(item_id: str) -> str:
    from . import case_data as case
    return (case.ITEMS.get(item_id) or {}).get("kind", "")


def link(engine, a: str, b: str) -> str:
    """Connect two notebook lines: link<t>1<t>id<t>title<t>text<t>new, or link<t>0<t>why."""
    r = engine.link(a, b)
    if not r.get("ok"):
        return line("link", 0, r.get("why", ""))
    return line("link", 1, r["added"], r["title"], r["text"], 1 if r.get("new") else 0)


NOT_HEARD = "The room is silent. The accusation could not be heard just now, and nothing was counted. Say it again in a moment."


def accuse(engine, accused: str, text: str, attached=()) -> str:
    """Name the killer and say why: verdict<t>outcome<t>ending title<t>ending text<t>can_retry,
    or refused<t>why (not counted as an attempt)."""
    r = engine.accuse(accused, text, tuple(attached))
    if not r.get("ok"):
        return line("refused", r.get("why", ""))
    if r.get("judge_error") and r.get("judged_by") == "rules":
        # The judging model failed twice, so the attempt was not counted. Showing the rules' own card
        # here would be a free reading of how many pillars landed, as often as the player liked.
        return line("refused", NOT_HEARD)
    title, text = ENDINGS.get(r.get("ending") or "", ("", ""))
    if r.get("can_retry") and r.get("outcome") == "not_enough":
        text = NOT_YET_CARD             # the night is not over: the epilogue is for the second time
    return line("verdict", r.get("outcome"), title, text, 1 if r.get("can_retry") else 0)


def hear_accusation(engine, text: str, heard=None, begin: bool = False) -> str:
    """The accusation said aloud, one breath at a time (Engine.hear_accusation):
    accuse<t>step<t>accused id<t>name<t>line to show<t>the words as heard, for again, who, why, confirm
    and dropped; once it is confirmed, the same answer as `accuse` above."""
    r = engine.hear_accusation(text, heard, begin=begin)
    if r["step"] == "refused":
        return line("refused", r.get("why", ""))
    if r["step"] == "verdict":
        if r.get("judge_error") and r.get("judged_by") == "rules":
            return line("refused", NOT_HEARD)
        title, words = ENDINGS.get(r.get("ending") or "", ("", ""))
        return line("verdict", r.get("outcome"), title, words, 1 if r.get("can_retry") else 0)
    from . import spoken
    who = r.get("accused") or ""
    return line("accuse", r["step"], who, spoken.name_of(who) if who else "", r.get("say", ""), r.get("text", ""))


def silence(engine) -> str:
    """Six o'clock, and the player names no one: verdict<t>silence<t>ending title<t>ending text<t>0,
    or refused<t>why if the case is already closed."""
    r = engine.silence()
    if not r.get("ok"):
        return line("refused", r.get("why", ""))
    return line("verdict", r["outcome"], ENDINGS[r["ending"]][0], SILENCE_CARD, 0)


# The card under a first "Not enough", while one accusation is left: NOTYET_070 in data/story/scenes.json.
NOT_YET_CARD = "You may say it once more before dawn."
# The card under "Not enough" when nobody was named: the caption of ENDING_SILENCE in data/story/scenes.json.
SILENCE_CARD = "You have nothing to tell them that they could write down."


# Ending cards, from CASE.md section 8. First wording by the director; story-audio-agent owns the final text.
ENDINGS = {
    "THE_TRUTH": ("The truth",
                  "Enzo hears you out. He lights a last cigarette with the gold lighter and finishes Arturo's "
                  "midnight speech himself, word for word. The launch comes in at dawn."),
    "ENOUGH": ("Enough",
               "Enzo Rinaldi is arrested at dawn, protesting with dignity. It is enough to hold him. "
               "The trial will be hard."),
    "NOT_ENOUGH": ("Not enough",
                   "Enzo talks his way out in front of everyone, gently. No charge. By autumn he is running Casa Vale."),
    "WRONG_LUCIA": ("The wrong person",
                    "Lucia Vale leaves the island between two carabinieri. On the lemon walk, Enzo lights a cigarette."),
    "WRONG_NICO": ("The wrong person",
                   "Nico Serra leaves the island between two carabinieri. On the lemon walk, Enzo lights a cigarette."),
}