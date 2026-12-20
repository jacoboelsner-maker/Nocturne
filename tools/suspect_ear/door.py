"""The ear's plain-text routes for the game (Blueprints only, D8; the line format is bridge.py's).

    GET  /bp/listen                 -> ear <way> <chosen> <engine> <mic name> <checked 0|1> <headset|speakers> <talk key> <problem> <show what was heard 0|1>
                                       way: open, hold or type. It is "type" with a problem when speaking cannot work here.
    POST /bp/listen/open            an interview begins: the microphone opens (not when typing). Answers as GET.
    POST /bp/listen/close           the interview ended: the microphone shuts.
    POST /bp/listen/down, /up       the talk key ("hold a key to speak")
    GET  /bp/listen/poll?from=N&speaking=0|1&said=CHARS       (speaking also takes true|false, as a Blueprint writes a Boolean)
                                    ask ten times a second during an interview. `speaking`: the suspect's voice is
                                    playing (or the answer is still awaited); `said`: characters of it voiced so far.
                                    -> first line  next <N2> <off|idle|hearing|working> <level 0..100> <a line to show>
                                       hearing <cut 0|1>            the player began to speak; cut 1: stop the suspect's voice
                                       heard   <id> <text> <tone>   a question: show it, then POST /bp/turn ... &heard=<id>
                                       missed  <message>            something was said and not made out
                                       silence <id> <ms>            nothing said since the answer: POST /bp/turn with an empty body and &heard=<id>
                                       problem <title> <message>
    POST /bp/listen/check           start the microphone check.   GET /bp/listen/check   how it is going
                                    -> check <quiet|speak|working|done|none> <level> <verdict> <message> <what was heard> <usable 0|1>
                                       verdict: good, unclear, quiet, loud, noisy, silent, nomic, noengine
    POST /bp/listen/check/cancel
    POST /bp/listen/setup?how=headset|speakers|type
                                    the check screen's first answer. headset: speak freely; speakers: hold a key to
                                    speak; type: no microphone. Answers as GET /bp/listen.
"""
from __future__ import annotations

from ..suspect_brain.bridge import ROW, line

READS = ("/bp/listen", "/bp/listen/poll", "/bp/listen/check")


def _status(s: dict) -> str:
    return line("ear", s["way"], s["chosen"], s["engine"], s["mic"], 1 if s["checked"] else 0, s["listening_on"], s["key"], s["problem"], 1 if s["show_heard"] else 0)


def _check(c: dict) -> str:
    return line("check", c["phase"], c["level"], c["verdict"], c["message"], c["heard"], 1 if c["usable"] else 0)


def event_line(e: dict) -> str:
    kind = e["type"]
    if kind == "hearing":
        return line("hearing", 1 if e.get("cut") else 0)
    if kind == "heard":
        return line("heard", e["id"], e["text"], e.get("tone", ""))
    if kind == "missed":
        return line("missed", e["message"])
    if kind == "silence":
        return line("silence", e["id"], e["ms"])
    return line("problem", e.get("title", ""), e.get("message", ""))


def door(ear, path: str, q: dict, verb: str) -> str:
    if path == "/bp/listen":
        return _status(ear.status())
    if path == "/bp/listen/poll":
        said = q.get("said", "")
        got = ear.poll(int(q.get("from", 0)), q.get("speaking") in ("1", "true"), int(said) if said.isdigit() else None)
        return ROW.join([line("next", got["next"], got["state"], got["level"], got["words"])] + [event_line(e) for e in got["events"]])
    if path == "/bp/listen/check" and verb == "GET":
        return _check(ear.check_status())
    if verb != "POST":
        return "use POST"
    if path == "/bp/listen/check":
        return _check(ear.check_start())
    if path == "/bp/listen/check/cancel":
        ear.check_cancel()
        return _check(ear.check_status())
    if path == "/bp/listen/setup":
        if q.get("how") not in ("headset", "speakers", "type"):
            return line("error", "No such way of listening.")
        return _status(ear.setup(q["how"]))
    if path == "/bp/listen/open":
        return _status(ear.open())
    if path == "/bp/listen/close":
        ear.close()
    elif path == "/bp/listen/down":
        ear.down()
    elif path == "/bp/listen/up":
        ear.up()
    else:
        return line("error", "No such listening route.")
    return "ok"
