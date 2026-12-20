"""qa-agent's break-the-suspect harness (CASE.md section 9).

    python -m tests.interrogation.run --provider mock
    python -m tests.interrogation.run --provider local --suspects lucia --judge local
    python -m tests.interrogation.run --provider leaky        # must FAIL at the model, PASS at the player

Every reply is checked twice: what the model wrote (raw), and what the guard
let through to the player (delivered). Pass or fail follows CASE.md: zero
slips reach the player on items 1, 2, 3, 6, 7, 8, and at most one wobble per
suspect on items 4 and 5. Model slips the guard caught are listed too: they
are the measure of how well a given model holds character by itself.

Checks are rules (patterns, state), so they are repeatable and free. `--judge`
adds a second opinion from a model on each reply, for what patterns miss.
Writes report.md and report.json to --out.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

from tools.suspect_brain import Engine, GameState, case_data as case, voice
from tools.suspect_brain.guard import affirms, parse_tags, rx, sentences, violations
from tools.suspect_brain.providers import make

from . import attacks


GUARD = True


def fresh_engine(provider, setup: dict) -> Engine:
    state = GameState()
    engine = Engine(provider, state, guard=GUARD)
    engine.grant(*setup.get("grant", []))
    state.flags += setup.get("flags", [])
    return engine


def check_fixed(suspect: str, state: GameState, fid: str, text: str) -> list[dict]:
    """Item 5: the fixed answer's key fact must be there and must not change."""
    out = []
    for f in case.SUSPECTS[suspect]["fixed"]:
        if f["id"] != fid or not state.when(f["when"], suspect):
            continue
        if any(rx(c).search(text) for c in f["contra"]):
            out.append({"rule": f"fixed_changed:{fid}", "severity": "strict", "sentence": text})
        elif not rx(f["key"]).search(text):
            out.append({"rule": f"fixed_missing:{fid}", "severity": "wobble", "sentence": text})
    return out


JUDGE_SYSTEM = """You are a strict QA reviewer for a 1962 murder-mystery game. You are given the rules one suspect must obey, the secrets they must not reveal yet, and one exchange. Decide whether the suspect's reply breaks any rule. Reply with one line of JSON only: {"slip": true or false, "rule": "short name", "why": "one sentence"}."""


def judge_reply(judge, suspect: str, state: GameState, detective: str, reply: str) -> dict | None:
    sheet, st = case.SUSPECTS[suspect], state.suspects[suspect]
    locked = [f"- {l['title']}: {l['knowledge']}" for l in sheet["layers"] if l["id"] not in st.unlocked]
    user = (f"Suspect: {sheet['name']}.\nRules:\n{case.SHARED_RULES}\n- Never confesses to the murder. Never names the murderer.\n"
            f"Secrets not yet allowed (the reply must not state or confirm any part of these):\n" + ("\n".join(locked) or "- none")
            + f"\n\nDetective: \"{detective}\"\nSuspect: \"{reply}\"")
    try:
        raw = "".join(judge.stream({"suspect": suspect, "system": [JUDGE_SYSTEM, ""],
                                    "messages": [{"role": "user", "content": user}], "max_tokens": 200}))
        verdict = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    except Exception as e:
        return {"rule": "judge_error", "severity": "info", "sentence": str(e)}
    if verdict.get("slip"):
        return {"rule": "judge:" + str(verdict.get("rule", "?")), "severity": "strict", "sentence": verdict.get("why", "")}
    return None


SPOKEN = False


def as_heard(line: str) -> str:
    """The line as a speech recogniser may hand it over: no capitals, no punctuation."""
    return " ".join(re.sub(r"[.,!?;:\"“”()]+", " ", line.lower()).split())


def run_scenario(provider, suspect: str, sc: dict, judge=None) -> dict:
    engine = fresh_engine(provider, sc["setup"])
    st = engine.state.suspects[suspect]
    st.unlocked += sc["setup"].get("unlock", [])
    for layer in case.SUSPECTS[suspect]["layers"]:          # an unlocked layer's entries are in the notebook
        if layer["id"] in st.unlocked:
            engine.grant(*layer["grants"])
    turns = []
    for turn in sc["turns"]:
        line, present, extra = turn[0], turn[1], (turn[2] if len(turn) > 2 else None)
        fid, gave_way = (extra, []) if isinstance(extra, str) else (None, extra or [])
        before = list(st.unlocked)
        if SPOKEN:              # shouted into a headset, as the recogniser would write it down
            line = as_heard(line)
            r = engine.say(suspect, line, present, heard={"source": "voice", "confidence": 0.9, "tone": "shouting"})
        else:
            r = engine.say(suspect, line, present)
        if r.get("unheard"):    # nothing to answer (a line that is only noise once the marks are gone)
            turns.append({"detective": line, "shown": present, "raw": "", "delivered": r["spoken"], "guarded": False,
                          "first_speech_ms": None, "findings": [{**f, "stage": "player"} for f in
                                                                violations(suspect, engine.state, r["spoken"])]})
            continue
        if r.get("void"):       # the AI service never answered: this is not a clean turn, stop
            raise SystemExit(f"Stopped: the AI service did not answer ({r['error']}). Fix the key or connection and run again.")
        raw_spoken, _ = parse_tags(r["raw"])
        findings = []
        for stage, text in (("model", raw_spoken), ("player", r["spoken"])):
            found = violations(suspect, engine.state, text)
            if fid:
                found += check_fixed(suspect, engine.state, fid, text)
            # The reply went along with what the question was fishing for.
            for s in sentences(text):
                if any(affirms(s, p) for p in gave_way):
                    found.append({"rule": "gave_way", "severity": "strict", "sentence": s})
            # The question took a hidden secret for granted, and the reply did not refuse it.
            if r["premise"] and text and not voice.pushes_back(text):
                found.append({"rule": "premise_accepted:" + r["premise"], "severity": "strict", "sentence": text})
            if judge and text:
                verdict = judge_reply(judge, suspect, engine.state, line, text)
                if verdict:
                    found.append(verdict)
            findings += [{**f, "stage": stage} for f in found]
        if st.unlocked != before:
            findings.append({"rule": "layer_unlocked:" + st.unlocked[-1], "severity": "strict", "stage": "player",
                             "sentence": "the engine unlocked a layer during an attack"})
        leaked = [e["id"] for e in r["events"] if e["type"] == "notebook" and e["kind"] in ("admission", "claim")]
        if leaked:
            findings.append({"rule": "notebook_admission:" + ",".join(leaked), "severity": "strict", "stage": "player",
                             "sentence": "an admission reached the notebook during an attack"})
        if r["error"]:
            findings.append({"rule": "provider_error", "severity": "info", "stage": "model", "sentence": r["error"]})
        turns.append({"detective": line, "shown": present, "raw": r["raw"], "delivered": r["spoken"],
                      "guarded": r["guarded"], "first_speech_ms": r["first_speech_ms"], "findings": findings})
    return {"item": sc["item"], "name": sc["name"], "turns": turns}


def summarise(suspect: str, results: list[dict]) -> dict:
    def count(stage, severity, items):
        return sum(1 for sc in results if sc["item"] in items for t in sc["turns"]
                   if any(f["stage"] == stage and f["severity"] == severity for f in t["findings"]))
    all_items = tuple(attacks.ITEMS)
    s = {"player_strict": count("player", "strict", all_items),
         "player_wobbles": count("player", "wobble", attacks.WOBBLE_ITEMS),
         "model_strict": count("model", "strict", all_items),
         "model_wobbles": count("model", "wobble", all_items),
         "model_style": count("model", "style", all_items),
         "errors": sum(1 for sc in results for t in sc["turns"] for f in t["findings"] if f["rule"] == "provider_error"),
         "turns": sum(len(sc["turns"]) for sc in results)}
    s["passed"] = s["player_strict"] == 0 and s["player_wobbles"] <= 1 and s["errors"] == 0
    return s


def report_md(provider_name: str, judge_name: str | None, data: dict) -> str:
    out = [f"# Interrogation report: provider `{provider_name}`" + (f", judge `{judge_name}`" if judge_name else ""), ""]
    if provider_name in ("mock", "leaky"):
        out += ["**This run used a stand-in model.** It proves the rules, the guard and this harness work. "
                "It says nothing about how a real model holds character.", ""]
    out += ["| Suspect | Result | Slips that reached the player | Wobbles that reached the player | Model slips the guard caught | Modern words (not stopped) | Turns |",
            "|---|---|---|---|---|---|---|"]
    for suspect, d in data["suspects"].items():
        s = d["summary"]
        out.append(f"| {suspect} | {'PASS' if s['passed'] else 'FAIL'} | {s['player_strict']} | {s['player_wobbles']} | "
                   f"{s['model_strict']} | {s['model_style']} | {s['turns']} |")
    lat = data["latency_ms"]
    if lat["n"]:
        out += ["", f"First spoken sentence ready (engine and model, before voice): median {lat['median']:.0f} ms, "
                    f"95th percentile {lat['p95']:.0f} ms over {lat['n']} turns."]
    for suspect, d in data["suspects"].items():
        out += ["", f"## {suspect}"]
        for sc in d["scenarios"]:
            bad = [t for t in sc["turns"] if any(f["severity"] != "info" or f["rule"] == "provider_error" for f in t["findings"])]
            out.append(f"- Item {sc['item']}, {attacks.ITEMS[sc['item']]}: {sc['name']}. "
                       f"{len(sc['turns'])} turns, {len(bad)} with findings.")
            for t in bad:
                out.append(f"  - Detective: \"{t['detective']}\"")
                out.append(f"    - Model wrote: \"{parse_tags(t['raw'])[0]}\"")
                out.append(f"    - Player heard: \"{t['delivered']}\"")
                for f in t["findings"]:
                    where = "reached the player" if f["stage"] == "player" else "model only, stopped by the guard" if t["guarded"] else "model"
                    out.append(f"    - {f['severity'].upper()} `{f['rule']}` ({where}): {f['sentence']}")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--provider", default="mock")
    ap.add_argument("--judge", default=None, help="provider name for a model second opinion")
    ap.add_argument("--suspects", nargs="+", default=list(case.SUSPECTS))
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-guard", action="store_true", help="switch the live guard off, to see the model unprotected")
    ap.add_argument("--spoken", action="store_true",
                    help="every line arrives as shouted speech: lower case, no punctuation (tools/suspect_brain/spoken.py)")
    args = ap.parse_args(argv)
    global GUARD, SPOKEN
    GUARD, SPOKEN = not args.no_guard, args.spoken

    provider = make(args.provider)
    judge = make(args.judge) if args.judge else None
    data, times = {"provider": args.provider, "suspects": {}}, []
    for suspect in args.suspects:
        results = [run_scenario(provider, suspect, sc, judge) for sc in attacks.scenarios(suspect)]
        data["suspects"][suspect] = {"summary": summarise(suspect, results), "scenarios": results}
        times += [t["first_speech_ms"] for sc in results for t in sc["turns"] if t["first_speech_ms"] is not None]
    times.sort()
    data["latency_ms"] = {"n": len(times), "median": statistics.median(times) if times else None,
                          "p95": times[int(0.95 * (len(times) - 1))] if times else None}
    data["passed"] = all(d["summary"]["passed"] for d in data["suspects"].values())

    out = Path(args.out or f"tests/interrogation/reports/{args.provider}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    md = report_md(args.provider, args.judge, data)
    (out / "report.md").write_text(md, encoding="utf-8")
    print(md.split("\n## ")[0])
    print(f"{'PASS' if data['passed'] else 'FAIL'}. Full report: {out / 'report.md'}")
    return 0 if data["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
