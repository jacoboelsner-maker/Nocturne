"""More of the plain-text door (bridge.py), for the screens in docs/UI_SPEC.md:
the notebook as rows, connecting two lines, the accusation, and the AI key
screen's test, select and forget. Same format: fields split by "<t>", rows by
"<br>". No reply contains a key, and no reply says which parts of an
accusation counted (that would be a hint for the retry).

    GET  /bp/entries?game=g1
         -> "count <n>", then one row per notebook line, oldest first:
            entry <id> <kind> <tab> <label> <title> <text> <quote> <time> <leads>
            tab    lucia | nico | enzo | villa | mine      (the index tab it files under)
            label  the small line under the title ("Seen in the study", "Lucia Vale, admitted")
            leads  "Nico: Have you seen this before? | Enzo: Is this yours?" (may be empty)
            time   the in-game clock when the line was written; empty until the game has a clock
    GET  /bp/shown?game=g1&suspect=lucia
         -> "shown <id> <id> ..."                 lines this suspect has already been shown
    POST /bp/link?game=g1&a=E1&b=C16
         -> "linked <id> <kind> <title> <text> <new 0|1> <leads>"   or   "none <message>"
    POST /bp/accuse?game=g1&accused=enzo&attached=C05,N3      body: the explanation, as typed
         -> "verdict <outcome> <ending> <can_retry 0|1>"
            "short <message>"                     too few words; not counted as an attempt
            "closed <ending>"                     the case was already closed
            "problem <kind> <action> <title> <message>"   not judged, not counted
    GET  /bp/case?game=g1
         -> "case <attempts> <closed 0|1> <last ending or none>"
    GET  /bp/services
         -> "ready <0|1> <service> <using>", then per service:
            service <id> <name> <maker> <has_key 0|1> <key hint> <model> <key starts> <fast label> <fast cost> <best label> <best cost> <free 0|1>
    POST /bp/test?service=claude&model=fast       body: the key (empty tests the saved key)
         -> "ok <message>" or "error <title> <message>"       nothing is saved
    POST /bp/select?service=claude&model=best     ("local" = the AI on this PC)
    POST /bp/forget?service=claude
         -> the same reply as /bp/services
"""
from . import case_data as case
from .bridge import ROW, line
from .leads import leads_for

ROOMS = {"parlor": "Seen in the parlor", "study": "Seen in the study", "terrace": "Seen on the terrace"}
BY_KIND = {"admission": "{name}, admitted", "claim": "{name}, a new story", "story": "{name}",
           "testimony": "{name}", "fact": "{name}"}
NO_LINK = "These two don't connect."
TOO_SHORT = "Say how, when and why."


def _leads(item_id: str) -> str:
    return " | ".join(f"{name}: {subject}" for _, name, subject in leads_for(item_id))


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
    rows = []
    for e in engine.state.notebook.values():
        tab, label = describe(e)
        rows.append(line("entry", e.id, e.kind, tab, label, e.title, e.text, e.quote, "", _leads(e.id)))
    return ROW.join([line("count", len(rows))] + rows)


def shown(engine, suspect: str) -> str:
    if suspect not in case.SUSPECTS:
        return line("shown")
    return line("shown", *engine.state.suspects[suspect].shown)


def link(engine, a: str, b: str) -> str:
    result = engine.link(a, b)
    if not result.get("ok"):
        return line("none", NO_LINK)
    return line("linked", result["added"], result["kind"], result["title"], result["text"],
                1 if result["new"] else 0, _leads(result["added"]))


def accuse(engine, accused: str, text: str, attached: str, lock=None) -> str:
    ids = [i.strip() for i in (attached or "").split(",") if i.strip()]
    if lock is not None:
        with lock:
            result = engine.accuse(accused, text, ids)
    else:
        result = engine.accuse(accused, text, ids)
    if result.get("ok"):
        return line("verdict", result["outcome"], result["ending"], 1 if result["can_retry"] else 0)
    if result.get("problem"):
        p = result["problem"]
        return line("problem", p.get("kind"), p.get("action"), p.get("title"), p.get("message"))
    if result.get("why") == "the case is closed":
        return line("closed", _last_ending(engine))
    return line("short", TOO_SHORT)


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
    out = [line("ready", 1 if o["ready"] else 0, o["service"] or "", o["using"] or "")]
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
    return services(player_ai)


def forget(player_ai, service: str) -> str:
    try:
        player_ai.forget(service)
    except (ValueError, KeyError) as e:
        return line("error", "Not available", str(e).strip("'\""))
    return services(player_ai)
