"""More of the plain-text door (bridge.py), for the screens in docs/UI_SPEC.md:
the notebook as rows with their index tab, label and "Ask about" lines, what a
suspect has been shown, the state of the case, and the AI key screen's
services, test, select and forget. Connecting and accusing are in bridge.py. Same format: fields split by "<t>", rows by
"<br>". No reply contains a key, and no reply says which parts of an
accusation counted (that would be a hint for the retry).

    GET  /bp/entries?game=g1
         -> "count <n>", then one row per notebook line, oldest first:
            entry <id> <kind> <tab> <label> <title> <text> <quote> <time> <leads>
            tab    lucia | nico | enzo | villa | mine      (the index tab it files under)
            label  the small line under the title ("Seen in the study", "Lucia Vale, admitted")
            leads  "Nico: Have you seen this before? | Enzo: Is this yours?" (may be empty)
            time   the time of night the line was written, "23:42" (clock.py); empty for a line from a
                   night kept before there was a clock
    GET  /bp/shown?game=g1&suspect=lucia
         -> "shown <id> <id> ..."                 lines this suspect has already been shown
    GET  /bp/case?game=g1
         -> "case <attempts> <closed 0|1> <last ending or none>"
    GET  /bp/services
         -> "ready <0|1> <service> <using> <state of the free AI, or empty>", then per service:
            service <id> <name> <maker> <has_key 0|1> <key hint> <model> <key starts> <fast label> <fast cost> <best label> <best cost> <free 0|1>
    POST /bp/test?service=claude&model=fast       body: the key (empty tests the saved key)
         -> "ok <message>" or "error <title> <message>"       nothing is saved
    POST /bp/select?service=claude&model=best     ("local" = the AI on this PC)
    POST /bp/forget?service=claude
         -> the same reply as /bp/services
"""
from . import case_data as case
from .bridge import ROW, line, ready_line
from .clock import hhmm

ROOMS = {"parlor": "Seen in the parlor", "study": "Seen in the study", "terrace": "Seen on the terrace"}
BY_KIND = {"admission": "{name}, admitted", "claim": "{name}, a new story", "story": "{name}",
           "testimony": "{name}", "fact": "{name}"}


def _leads(leads: dict, item_id: str) -> str:
    return " | ".join(leads.get(item_id, []))


def describe(entry) -> tuple:
    """(tab, label) for one notebook entry: where it files and the small line under its title."""
    item = case.ITEMS.get(entry.id, {})
    if entry.kind in ("contradiction", "deduction"):
        return "mine", f"My reasoning: a {entry.kind}"
    by = item.get("by")
    if by in case.SUSPECTS:
        return by, BY_KIND.get(entry.kind, "{name}").format(name=case.SUSPECTS[by]["name"])
    return "villa", ROOMS.get(item.get("room"), "Seen in the villa")


def entries(engine) -> str:
    from .bridge import leads_now
    rows, leads = [], leads_now(engine.state)
    for e in engine.state.notebook.values():
        tab, label = describe(e)
        rows.append(line("entry", e.id, e.kind, tab, label, e.title, e.text, e.quote,
                         "" if e.at is None else hhmm(e.at), _leads(leads, e.id)))
    return ROW.join([line("count", len(rows))] + rows)


def attachable(engine) -> str:
    """The notebook lines that can be laid beside an accusation, oldest first: pick<t>id<t>title, or "none".
    Readable dressing (kind "note") is left out: it is not evidence, and the judge would drop it anyway."""
    rows = [line("pick", e.id, e.title) for e in engine.state.notebook.values() if e.kind != "note"]
    return ROW.join(rows) or "none"


def shown(engine, suspect: str) -> str:
    if suspect not in case.SUSPECTS:
        return line("shown")
    return line("shown", *engine.state.suspects[suspect].shown)


def _last_ending(engine) -> str:
    from .accusation import OUTCOMES
    acc = engine.state.accusations
    if not acc:
        return "none"
    last = acc[-1]
    return OUTCOMES.get(last["outcome"]) or f"WRONG_{last['accused'].upper()}"


def case_status(engine) -> str:
    return line("case", len(engine.state.accusations), 1 if engine.state.case_closed else 0, _last_ending(engine))


def _money(usd) -> str:
    return "free daily allowance" if not usd else f"about ${usd:.2f}"


def services(player_ai) -> str:
    o = player_ai.options()
    out = [ready_line(player_ai, o)]
    for s in o["services"]:
        m = {x["choice"]: x for x in s["models"]}
        free = any(x.get("free_daily") for x in s["models"])
        cost = lambda c: "free daily allowance" if m[c].get("free_daily") else _money(m[c]["cost_typical_usd"])
        out.append(line("service", s["id"], s["name"], s["company"], 1 if s["has_key"] else 0, s["key_hint"] or "",
                        s["model"], s["key_looks_like"], m["fast"]["label"], cost("fast"),
                        m["best"]["label"], cost("best"), 1 if free else 0))
    return ROW.join(out)


def test_key(player_ai, service: str, key: str, model: str | None) -> str:
    """Try a typed key (or, with none typed, the saved one) without saving anything."""
    try:
        result = player_ai.test(service or None, key or None, model)
    except (ValueError, KeyError) as e:
        return line("error", "That key was not accepted", str(e).strip("'\""))
    if result.get("ok"):
        ms = result.get("first_word_ms")
        return line("ok", f"Connected. First word in {ms / 1000:.1f} s." if isinstance(ms, (int, float)) else "Connected.")
    p = result.get("problem") or {}
    return line("error", p.get("title") or "That key did not work", p.get("message") or "")


def select(player_ai, service: str, model: str | None) -> str:
    try:
        player_ai.select(service, model)
    except (ValueError, KeyError) as e:
        return line("error", "Not available", str(e).strip("'\""))
    except OSError:
        return line("error", "Windows would not save that", "Nothing was changed. Try again.")
    return services(player_ai)


def forget(player_ai, service: str) -> str:
    try:
        player_ai.forget(service)
    except (ValueError, KeyError) as e:
        return line("error", "Not available", str(e).strip("'\""))
    except OSError:
        return line("error", "Windows would not save that", "Nothing was changed. Try again.")
    return services(player_ai)
