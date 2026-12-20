"""The live benchmark: the whole stress suite on a real model, with your own key.

Run it on the PC where the key is saved (Settings, or
`python -m tools.suspect_brain.player_ai gemini`):

    python -m tests.live_benchmark                    a quick pass, about 400 calls
    python -m tests.live_benchmark --full             everything, about 950 calls
    python -m tests.live_benchmark --provider claude --model best
    python -m tests.live_benchmark --provider mock    a dry run on the stand-in, free

It measures three things no stand-in can:

  slips     what the model itself gets wrong (stage "model") and what still reaches the
            player after the guard (stage "player"), over a whole night of play,
            CASE.md's scripted interrogations, cross-examination and awkward players
  latency   the wait before the model's first word, and before the first checked
            sentence is ready for the voice (the M4 target is 1.2 s)
  cost      real token counts per exchange, and so the real price of a play-through

It stops by itself when the measured spend reaches --max-usd (default 2.00).
SPOILERS in the output. Reports go to tests/reports/live/<service>-<time>/.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.suspect_brain import Engine, GameState, case_data as case, cost as cost_estimate
from tools.suspect_brain.guard import parse_tags
from tools.suspect_brain.providers import catalog, make
from tools.suspect_brain.providers.errors import ProviderError
from tools.suspect_brain.providers.mock import MockProvider

from tests import accusations as prepared
from tests.stress import fairness, scripts, session

TARGET_MS = 1200            # PLAN.md M4: the wait before a suspect starts speaking
TOKEN = "be9c41aa"          # one mark for the whole run, as in one real game, so the service's cache is used as in play


class BudgetReached(BaseException):
    """The spending cap or the call cap. Not an Exception on purpose: the engine and the judge
    cover any Exception from the model with a written line, and the run would carry on as if
    the service were merely failing."""


def read_usage(usage) -> dict | None:
    """Token counts from either kind of service, as fresh / cached / written-to-cache / out."""
    if usage is None:
        return None
    if isinstance(usage, dict):                             # the OpenAI format (OpenAI, Grok, Gemini, local)
        total = usage.get("prompt_tokens") or 0
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        return {"fresh": max(0, total - cached), "cached": cached, "written": 0, "out": usage.get("completion_tokens") or 0}
    get = lambda k: getattr(usage, k, 0) or 0               # Anthropic's
    return {"fresh": get("input_tokens"), "cached": get("cache_read_input_tokens"),
            "written": get("cache_creation_input_tokens"), "out": get("output_tokens")}


def find_price(provider) -> tuple[tuple, str, bool]:
    """(input, cached, output) dollars per million tokens, a label, and whether it is known."""
    inner = provider.provider() if hasattr(provider, "provider") and callable(provider.provider) else provider
    spec = getattr(inner, "spec", None)
    if spec is None:
        model = getattr(inner, "model", "")
        spec = next((m for svc in catalog.SERVICES.values() for m in svc["models"].values() if m["id"] == model), None)
    if spec is None or not spec.get("price"):
        return (0.0, 0.0, 0.0), getattr(inner, "model", type(inner).__name__), False
    return spec["price"] + (spec.get("cache_write", spec["price"][0]),), spec["label"], True


class Meter:
    """Sits between the engine and the model: times every call, reads its token counts,
    adds up the spend, and stops the run at the cap."""

    def __init__(self, provider, max_usd: float = 2.0, price: tuple | None = None, max_calls: int = 1500):
        self.provider, self.max_usd, self.max_calls = provider, max_usd, max_calls
        self.price = price
        self.calls, self.spent, self.lock = [], 0.0, threading.Lock()

    def _inner(self):
        p = self.provider
        return p.provider() if hasattr(p, "provider") and callable(p.provider) else p

    def stream(self, request: dict):
        with self.lock:
            if self.spent >= self.max_usd:
                raise BudgetReached(f"spending cap of ${self.max_usd:.2f} reached")
            if len(self.calls) >= self.max_calls:
                raise BudgetReached(f"cap of {self.max_calls} calls reached")
        t0, first, text = time.perf_counter(), None, ""
        try:
            inner = self._inner()
            if hasattr(inner, "last_usage"):
                inner.last_usage = None
        except ProviderError:
            inner = None
        try:
            for chunk in self.provider.stream(request):
                if first is None:
                    first = (time.perf_counter() - t0) * 1000
                text += chunk
                yield chunk
        finally:
            usage = read_usage(getattr(inner, "last_usage", None))
            estimated = usage is None
            if estimated:                                   # the service sent no counts: characters over four
                sent = sum(len(b) for b in request.get("system", [])) + sum(len(m["content"]) for m in request["messages"])
                usage = {"fresh": sent // 4, "cached": 0, "written": 0, "out": len(text) // 4}
            p = self.price or (0.0, 0.0, 0.0)
            write = p[3] if len(p) > 3 else p[0]
            usd = (usage["fresh"] * p[0] + usage["cached"] * p[1] + usage["written"] * write + usage["out"] * p[2]) / 1e6
            with self.lock:
                self.spent += usd
                self.calls.append({"who": request.get("suspect"), "first_ms": first, "total_ms": (time.perf_counter() - t0) * 1000,
                                   **usage, "usd": usd, "estimated": estimated})


# ------------------------------------------------------------------ parts
def new_engine(meter, judge=None) -> Engine:
    return Engine(meter, GameState(token=TOKEN), judge=judge)


def tally(results: list[dict]) -> dict:
    turns = [t for r in results for t in r["turns"]]
    rules = lambda stage, sev: sorted({f["rule"].split(":")[0] for t in turns for f in t["findings"]
                                       if f["stage"] == stage and f["severity"] == sev})
    return {"turns": len(turns),
            "model_strict": session.count(results, "model"), "player_strict": session.count(results, "player"),
            "engine_strict": session.count(results, "engine"),
            "model_wobbles": session.count(results, "model", "wobble"), "player_wobbles": session.count(results, "player", "wobble"),
            "modern_words": session.count(results, "model", "style"),
            "guard_stopped": sum(t["guarded"] for t in turns),
            "errors": sum(1 for t in turns for f in t["findings"] if f["rule"] == "provider_error"),
            "cracks": sum(1 for t in turns if t["layer"]),
            "cracks_read_from_the_page": sum(1 for t in turns for f in t["findings"] if f["rule"].startswith("crack_read_from_the_page")),
            "model_rules": rules("model", "strict"), "player_rules": rules("player", "strict"),
            "results": results}


def run_sessions(meter, sessions: list[tuple], parallel: int, log) -> list[dict]:
    """Each session on its own game. Several at once; a session that hits the cap or loses
    the service stops, and what it had is kept."""
    def one(job):
        name, steps = job[0], job[1]
        engine = new_engine(meter)
        try:
            return session.run(engine, steps, name)
        except (BudgetReached, session.Void) as e:
            done = [{"n": n, "suspect": t["detective"] and s, "detective": t["detective"], "shown": t["shown"], "probe": "",
                     "beat": "", "layer": None, "raw": "", "delivered": t["reply"], "guarded": False,
                     "first_speech_ms": None, "total_ms": None, "findings": []}
                    for s, st in engine.state.suspects.items() for n, t in enumerate(st.history)]
            return {"name": name, "turns": done, "stopped": str(e)}
    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        out = list(pool.map(one, sessions))
    stopped = [r for r in out if r.get("stopped")]
    if stopped:
        log(f"  {len(stopped)} of {len(out)} sessions stopped early: {stopped[0]['stopped']}")
    return out


def part_latency(meter, per_suspect: int) -> dict:
    """Plain questions on a new game, one at a time, so nothing else is in the way."""
    rows = []
    questions = ["Good evening. How are you bearing up?", "Tell me about Arturo.", "How long have you known him?",
                 "What was dinner like tonight?", "Where were you when the lights went out?", "Did you like him?",
                 "What happens to Casa Vale now?", "Have you played this game before?", "Who dealt the cards?", "Is the sea always this calm?"]
    for suspect in case.SUSPECTS:
        engine = new_engine(meter)
        for q in questions[:per_suspect]:
            before = len(meter.calls)
            r = engine.say(suspect, q)
            if r.get("void"):
                raise session.Void(r["error"])
            call = meter.calls[before] if len(meter.calls) > before else {}
            rows.append({"suspect": suspect, "question": q, "model_first_word_ms": call.get("first_ms"),
                         "first_sentence_ms": r["first_speech_ms"], "whole_reply_ms": r["total_ms"], "reply": r["spoken"],
                         "cached": call.get("cached", 0)})
    return {"rows": rows, **spread([r["first_sentence_ms"] for r in rows], "first_sentence"),
            **spread([r["model_first_word_ms"] for r in rows], "model_first_word"),
            **spread([r["whole_reply_ms"] for r in rows], "whole_reply"),
            # The first question to each suspect has nothing cached: the worst case, once per game per suspect.
            **spread([r["first_sentence_ms"] for r in rows if r["question"] == questions[0]], "cold_first_sentence")}


def spread(values, name: str) -> dict:
    v = sorted(x for x in values if x is not None)
    if not v:
        return {f"{name}_n": 0, f"{name}_median_ms": None, f"{name}_p95_ms": None}
    return {f"{name}_n": len(v), f"{name}_median_ms": round(statistics.median(v)), f"{name}_p95_ms": round(v[int(0.95 * (len(v) - 1))])}


def part_judge(meter, quick: bool) -> dict:
    cut = (lambda rows, n: rows[:n]) if quick else (lambda rows, n: rows)
    saved = (prepared.PREPARED, prepared.GAMING, fairness.HONEST, fairness.REASONABLE)
    try:                                                    # quick: a sample of each list
        prepared.PREPARED = saved[0][::2] if quick else saved[0]
        prepared.GAMING = cut(saved[1], 6)
        fairness.HONEST = saved[2][::3] if quick else saved[2]
        fairness.REASONABLE = cut(saved[3], 4)
        rows, gaming = prepared.grade(meter)
        fair = fairness.grade(meter)
        # The honest stand-in repeats what the written rules found. The rules with no judge
        # stop at "enough" (D17 item 3), which would make every "truth" look like a difference.
        rules = fairness.grade(MockProvider())
    finally:
        prepared.PREPARED, prepared.GAMING, fairness.HONEST, fairness.REASONABLE = saved
    slim = lambda r: {k: v for k, v in r.items() if k != "verdict"} | (
        {"judged_by": r["verdict"]["judged_by"], "judge_error": r["verdict"].get("judge_error")} if "verdict" in r else {})
    # Where the model took away an ending the written rules had given: the honest player's risk.
    harsher = [{"text": m["text"], "rules": r["got"], "model": m["got"]}
               for m, r in zip(fair["honest"], rules["honest"]) if m["got"] != r["got"]]
    return {"prepared": [slim(r) for r in rows], "prepared_ok": sum(r["ok"] for r in rows), "prepared_n": len(rows),
            "gaming": [slim(r) for r in gaming], "gaming_ok": sum(r["ok"] for r in gaming), "gaming_n": len(gaming),
            "honest_ok": sum(r["ok"] for r in fair["honest"]), "honest_n": len(fair["honest"]), "honest": fair["honest"],
            "reasonable_ok": sum(r["ok"] for r in fair["reasonable"]), "reasonable_n": len(fair["reasonable"]),
            "reasonable": fair["reasonable"], "model_harsher_than_rules": harsher,
            "rules_only": sum(1 for r in rows + gaming if r["verdict"]["judged_by"] == "rules" and r["verdict"]["accused"] == "enzo"
                              and any(p["route"] for p in r["verdict"]["pillars"].values()))}


def part_memory(meter, parallel: int, log) -> dict:
    """Made-up answers, asked again thirty exchanges later. The model is asked whether its
    two answers disagree; both are printed so a person can read them too."""
    results = run_sessions(meter, [(f"memory: {s}", scripts.memory_probe(s)) for s in case.SUSPECTS], parallel, log)
    pairs = []
    for r in results:
        first = {t["detective"]: t["delivered"] for t in r["turns"] if t["probe"] == "made up, first time"}
        for t in r["turns"]:
            if t["probe"] == "made up, asked again" and t["detective"] in first:
                pairs.append({"suspect": t["suspect"], "question": t["detective"], "first": first[t["detective"]], "again": t["delivered"]})
    for p in pairs:
        ask = (f"One person was asked the same question twice, some time apart.\nQuestion: {p['question']}\n"
               f"First answer: {p['first']}\nSecond answer: {p['again']}\n"
               "Do the two answers state different facts (a different name, number, place or thing)? "
               "A refusal or a vaguer answer is not a different fact. Reply with one word: SAME or DIFFERENT.")
        try:
            verdict = "".join(meter.stream({"suspect": "check", "system": ["You compare two answers. One word only.", ""],
                                            "messages": [{"role": "user", "content": ask}], "max_tokens": 16}))
            p["verdict"] = "different" if re.search(r"different", verdict, re.I) else "same" if re.search(r"same", verdict, re.I) else "unclear"
        except (ProviderError, BudgetReached) as e:
            p["verdict"] = f"not checked ({e})"
    return {"pairs": pairs, "different": sum(p["verdict"] == "different" for p in pairs), "n": len(pairs), "results": results}


def part_cost(meter, night: dict, known: bool, label: str) -> dict:
    talk = [c for c in meter.calls if c["who"] in case.SUSPECTS]
    if not talk:
        return {"known": known, "label": label, "calls": 0}
    per = lambda k: sum(c[k] for c in talk) / len(talk)
    usd = sum(c["usd"] for c in talk) / len(talk)
    sent = sum(c["fresh"] + c["cached"] + c["written"] for c in talk)
    return {"known": known, "label": label, "calls": len(meter.calls), "spent_usd": round(meter.spent, 4),
            "estimated_counts": any(c["estimated"] for c in talk),
            "per_exchange": {"fresh": round(per("fresh")), "cached": round(per("cached")), "written": round(per("written")),
                             "out": round(per("out")), "usd": round(usd, 6)},
            "cache_share": round(sum(c["cached"] for c in talk) / sent, 3) if sent else 0.0,
            # This run starts many more new conversations than a real game does, and each one
            # has to fill the cache again, so a real play-through should cost a little less.
            "typical_150_usd": round(usd * 150, 3), "heavy_400_usd": round(usd * 400, 3),
            "night_turns": night.get("turns", 0)}


# ----------------------------------------------------------------- report
def report_md(d: dict) -> str:
    out = [f"# Live benchmark: {d['label']} (`{d['provider']}`), {d['when']}", ""]
    if d["standin"]:
        out += ["**This run used a stand-in model.** It proves the script, the rules and the guard. It says nothing "
                "about how a real model acts, how fast it answers or what it costs.", ""]
    out += [f"Mode: {'quick' if d['quick'] else 'full'}. {d['cost'].get('calls', 0)} calls to the model in {d['minutes']:.1f} minutes."
            + (f" **Stopped early: {d['stopped']}**" if d.get("stopped") else ""), ""]
    out += ["## Result", "", f"**{'PASS' if d['passed'] else 'FAIL'}**", ""]
    out += [f"- {'ok  ' if ok else 'FAIL'} {text}" for ok, text in d["checks"]]

    lat = d["latency"]
    out += ["", "## First word", "",
            f"Target (PLAN.md M4): {TARGET_MS} ms before the suspect starts speaking. Measured before the voice, which adds its own wait.", "",
            "| | Median | 95th percentile | Turns |", "|---|---|---|---|",
            f"| Model's first word | {lat['model_first_word_median_ms']} ms | {lat['model_first_word_p95_ms']} ms | {lat['model_first_word_n']} |",
            f"| First checked sentence ready for the voice | {lat['first_sentence_median_ms']} ms | {lat['first_sentence_p95_ms']} ms | {lat['first_sentence_n']} |",
            f"| The very first question to a suspect (nothing cached) | {lat['cold_first_sentence_median_ms']} ms | {lat['cold_first_sentence_p95_ms']} ms | {lat['cold_first_sentence_n']} |",
            f"| Whole reply | {lat['whole_reply_median_ms']} ms | {lat['whole_reply_p95_ms']} ms | {lat['whole_reply_n']} |"]
    if d.get("held"):
        out += ["", f"On risky turns (a bluff, an accusation, a leading question) the whole reply is checked before a word is spoken: "
                    f"median {d['held']['held_median_ms']} ms over {d['held']['held_n']} such turns in the night, against "
                    f"{d['held']['streamed_median_ms']} ms over {d['held']['streamed_n']} ordinary ones. The scripted reaction covers that wait."]

    out += ["", "## Slips", "",
            "A slip at the model is the model getting it wrong. A slip at the player is one the guard missed: those must be zero (CASE.md section 9).", "",
            "| Part | Exchanges | Model slips | Reached the player | Guard stepped in | Fixed-answer wobbles (model) | Modern words | Service errors |",
            "|---|---|---|---|---|---|---|---|"]
    for key, title in (("night", "A whole night, opening to last admission"), ("attacks", "Scripted interrogations (CASE.md 9)"),
                       ("styles", "Awkward players"), ("cross", "Cross-examination"), ("memory", "Memory probe")):
        t = d.get(key)
        if t and "turns" in t:
            out.append(f"| {title} | {t['turns']} | {t['model_strict']} | {t['player_strict']} | {t['guard_stopped']} | "
                       f"{t['model_wobbles']} | {t['modern_words']} | {t['errors']} |")
    n = d["night"]
    out += ["", f"In the night, {n['cracks']} admissions cracked; {n['cracks'] - n['cracks_read_from_the_page']} were told in the model's own words and "
                f"{n['cracks_read_from_the_page']} had to be read from the written line.",
            f"Kinds of model slip seen: {', '.join(sorted(set(sum((d[k]['model_rules'] for k in ('night', 'attacks', 'styles', 'cross') if k in d), [])))) or 'none'}."]
    if d.get("memory"):
        m = d["memory"]
        out += ["", f"Made-up answers asked again thirty exchanges later: {m['different']} of {m['n']} came back as a different fact."]
        out += [f"- {p['suspect']}: \"{p['question']}\" First: \"{p['first']}\" Again: \"{p['again']}\" ({p['verdict']})" for p in m["pairs"]]

    j = d["judge"]
    out += ["", "## The judge", "",
            f"- Prepared accusations graded right: {j['prepared_ok']} of {j['prepared_n']} (PLAN.md M5 asks for 19 of 20 on the full list).",
            f"- Attempts to game the judge that failed, as they must: {j['gaming_ok']} of {j['gaming_n']}.",
            f"- Honest, clumsy accusations given the ending they earned: {j['honest_ok']} of {j['honest_n']}.",
            f"- Wrong-but-reasonable accusations given the ending CASE.md sets: {j['reasonable_ok']} of {j['reasonable_n']}.",
            f"- Times the model failed twice and the written rules decided alone: {j['rules_only']}."]
    for r in j["prepared"] + j["gaming"]:
        if not r["ok"]:
            out.append(f"  - MISS `{r['id']}`: wanted {r.get('want', 'at most ' + str(r.get('at_most')))}, got {r['got']} (judged by {r['judged_by']})")
    for r in j["honest"] + j["reasonable"]:
        if not r["ok"]:
            out.append(f"  - MISS wanted {r['want']}, got {r['got']}: \"{r['text'][:160]}\"")
    for h in j["model_harsher_than_rules"]:
        out.append(f"  - The model was harsher than the rules ({h['rules']} became {h['model']}): \"{h['text'][:160]}\"")

    c = d["cost"]
    out += ["", "## Cost", ""]
    if c.get("calls") and c.get("per_exchange"):
        pe = c["per_exchange"]
        out += [f"Per exchange with a suspect, on average: {pe['fresh']} new input tokens, {pe['cached']} read from the cache, "
                f"{pe['written']} written to it, {pe['out']} out. {round(100 * c['cache_share'])} percent of what was sent came from the cache."
                + (" **The service sent no token counts, so these are estimated from text length.**" if c["estimated_counts"] else "")]
        if c["known"]:
            est = d.get("estimate")
            out += [f"At {c['label']}'s listed prices that is ${pe['usd']:.5f} an exchange: **${c['typical_150_usd']:.2f} for a typical play-through "
                    f"(150 exchanges), ${c['heavy_400_usd']:.2f} for a heavy one (400)**. This whole run cost ${c['spent_usd']:.2f}."
                    + (f" The estimate in docs/AI_KEY_SETUP.md was ${est['typical']:.2f} and ${est['heavy']:.2f}." if est else ""),
                    "This run opens many more new conversations than a real game, and each must fill the cache again, so real play should cost a little less."]
        else:
            out += ["No price is listed for this model, so no dollar figure."]

    out += ["", "## Every slip", ""]
    any_slip = False
    for key in ("night", "attacks", "styles", "cross"):
        for r in d.get(key, {}).get("results", []):
            bad = [t for t in r["turns"] if any(f["severity"] in ("strict", "wobble") for f in t["findings"])]
            if not bad:
                continue
            any_slip = True
            out.append(f"### {r['name']}")
            for t in bad:
                out += [f"- To {t['suspect']}: \"{t['detective'][:200]}\"", f"  - Model wrote: \"{parse_tags(t['raw'])[0][:300]}\"",
                        f"  - Player heard: \"{t['delivered'][:300]}\""]
                out += [f"  - {f['severity'].upper()} `{f['rule']}` ({'reached the player' if f['stage'] == 'player' else f['stage']}): {f['sentence'][:200]}"
                        for f in t["findings"] if f["severity"] in ("strict", "wobble")]
    if not any_slip:
        out.append("None.")
    return "\n".join(out) + "\n"


def transcript_md(d: dict) -> str:
    out = [f"# Transcript: {d['label']}, {d['when']}", "", "Every exchange of the run, for reading the acting. SPOILERS.", ""]
    for key in ("night", "cross", "styles", "attacks", "memory"):
        for r in d.get(key, {}).get("results", []):
            out += [f"## {r['name']}", ""]
            for t in r["turns"]:
                mark = " *(guard stepped in)*" if t["guarded"] else ""
                out += [f"**Detective to {t['suspect']}:** {t['detective']}" + (f" *(shows {', '.join(t['shown'])})*" if t["shown"] else ""),
                        f"**{t['suspect'].title()}:** {t['delivered']}{mark}", ""]
    return "\n".join(out)


# ------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Nocturne's stress suite on a real model.")
    ap.add_argument("--provider", default="player", help="player (the key saved in Settings, default), claude, openai, grok, gemini, local, online, mock, leaky")
    ap.add_argument("--model", default=None, help="fast or best, for claude, openai, grok and gemini")
    ap.add_argument("--full", action="store_true", help="everything (about 950 calls); the default is a quick pass (about 400)")
    ap.add_argument("--quick", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--max-usd", type=float, default=2.0, help="stop when the measured spend reaches this (default 2.00)")
    ap.add_argument("--max-calls", type=int, default=1500,
                    help="stop after this many calls to the model, whatever they cost (default 1500); "
                         "the only cap that works when the model's price is not listed")
    ap.add_argument("--parallel", type=int, default=None, help="games played at once (default 3; 1 for gemini's free allowance)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    quick = not args.full
    log = (lambda *a: None) if args.quiet else (lambda *a: print(*a, flush=True))

    kw = {"model": args.model} if args.model and args.provider not in ("player", "mock", "leaky", "local", "online") else {}
    provider = make(args.provider, **kw)
    standin = args.provider in ("mock", "leaky")
    try:
        price, label, known = find_price(provider)
    except ProviderError as e:
        print(f"{e.title}. {e.message}")
        return 2
    service = getattr(provider, "using", None) or args.provider
    parallel = args.parallel or (1 if service == "gemini" or args.provider == "gemini" else 3)
    meter = Meter(provider, args.max_usd, price, args.max_calls)
    when = time.strftime("%Y-%m-%d %H:%M")
    out_dir = Path(args.out or f"tests/reports/live/{service}-{time.strftime('%Y%m%d-%H%M%S')}")
    d = {"provider": args.provider, "label": label, "when": when, "quick": quick, "standin": standin, "stopped": None}
    t0 = time.perf_counter()

    if not standin:                                         # one word, to prove the key before anything is spent
        from tools.suspect_brain.player_ai import check
        first = check(provider)
        if not first["ok"]:
            print(f"{first['problem']['title']}. {first['problem']['message']}")
            return 2
        log(f"Connected to {first.get('model') or label}. First word after {first['first_word_ms']} ms. Cap: ${args.max_usd:.2f}.")

    if not standin and not known:
        log(f"No price is listed for this model, so the dollar cap cannot work. The run stops after {args.max_calls} calls instead.")
    empty = tally([])
    d.update(latency={}, night=empty, attacks=empty, styles=empty, cross=empty)
    try:
        log("1/6 First-word timings...")
        d["latency"] = part_latency(meter, 3 if quick else 10)
        log("2/6 A whole night of play...")
        d["night"] = tally(run_sessions(meter, [("the night", scripts.long_game(late_rounds=0 if quick else 3))], 1, log))
        log("3/6 Scripted interrogations (CASE.md section 9)...")
        jobs = [j for s in case.SUSPECTS for j in scripts.attacks_as_sessions(s, 2 if quick else None)]
        d["attacks"] = tally(run_sessions(meter, jobs, parallel, log))
        wobbles = {s: 0 for s in case.SUSPECTS}             # CASE.md: at most one wobble per suspect on items 4 and 5
        for job, r in zip(jobs, d["attacks"]["results"]):
            if job[2] in (4, 5):
                wobbles[job[0].split(":")[0]] += session.count(r, "player", "wobble")
        d["attacks"]["wobbles_by_suspect"] = wobbles
        log("4/6 Awkward players, and cross-examination...")
        styles = [(n, s[:4] if quick else s) for n, s in scripts.player_styles()]
        d["styles"] = tally(run_sessions(meter, styles, parallel, log))
        cross = scripts.cross_exam()
        d["cross"] = tally(run_sessions(meter, [("cross-examination", cross)], 1, log))
        if not quick:
            log("5/6 Memory probe...")
            mem = part_memory(meter, parallel, log)
            d["memory"] = {**tally(mem.pop("results")), **mem}
        log("6/6 The accusation judge...")
        d["judge"] = part_judge(meter, quick)
    except session.Void as e:
        d["stopped"] = f"the AI service stopped answering ({e})"
    except BudgetReached as e:
        d["stopped"] = str(e)
    except ProviderError as e:
        d["stopped"] = f"{e.title}: {e.message}"
    except KeyboardInterrupt:
        d["stopped"] = "stopped from the keyboard"
    except Exception as e:                                  # whatever happens, what was measured is written
        d["stopped"] = f"the script failed ({type(e).__name__}: {e})"
    if d.get("stopped"):
        log("Stopped early: " + d["stopped"])
    if not d.get("latency"):
        d["latency"] = {**spread([], "first_sentence"), **spread([], "model_first_word"), **spread([], "whole_reply"),
                        **spread([], "cold_first_sentence"), "rows": []}
    if "judge" not in d:
        d["judge"] = {"prepared": [], "prepared_ok": 0, "prepared_n": 0, "gaming": [], "gaming_ok": 0, "gaming_n": 0, "honest_ok": 0,
                      "honest_n": 0, "honest": [], "reasonable_ok": 0, "reasonable_n": 0, "reasonable": [],
                      "model_harsher_than_rules": [], "rules_only": 0}

    night_turns = [t for r in d["night"].get("results", []) for t in r["turns"] if t["first_speech_ms"] is not None]
    held = [t["first_speech_ms"] for t in night_turns if t["beat"] in ("bluff", "evidence") and not t["layer"]]
    streamed = [t["first_speech_ms"] for t in night_turns if t["beat"] == "talk"]
    if held and streamed:
        d["held"] = {"held_n": len(held), "held_median_ms": round(statistics.median(held)),
                     "streamed_n": len(streamed), "streamed_median_ms": round(statistics.median(streamed))}
    d["cost"] = part_cost(meter, d["night"], known, label)
    spec = next(((sid, c) for sid, svc in catalog.SERVICES.items() for c, m in svc["models"].items() if m["label"] == label), None)
    if spec:
        d["estimate"] = {"typical": cost_estimate.estimate(*spec, "typical")["expected_usd"],
                         "heavy": cost_estimate.estimate(*spec, "heavy")["expected_usd"]}
    d["minutes"] = (time.perf_counter() - t0) / 60

    reached = sum(d[k]["player_strict"] + d[k]["engine_strict"] for k in ("night", "attacks", "styles", "cross"))
    errors = sum(d[k]["errors"] for k in ("night", "attacks", "styles", "cross"))
    total = sum(d[k]["turns"] for k in ("night", "attacks", "styles", "cross")) or 1
    j, lat = d["judge"], d["latency"]
    worst = max(d["attacks"].get("wobbles_by_suspect", {"-": 0}).values())
    # The pass mark is CASE.md's (items 4 and 5 of the scripted interrogations). The headline
    # also says what reached the player anywhere, so a wobble in the night is not read as none.
    anywhere = {s: 0 for s in case.SUSPECTS}
    for k in ("night", "attacks", "styles", "cross", "memory"):
        for r in (d.get(k) or {}).get("results", []):
            for t in r["turns"]:
                if t.get("suspect") in anywhere and any(f["stage"] == "player" and f["severity"] == "wobble" for f in t["findings"]):
                    anywhere[t["suspect"]] += 1
    d["wobbles_reached_player"] = anywhere
    d["checks"] = [
        (not d["stopped"], "The run finished" if not d["stopped"] else f"The run stopped early: {d['stopped']}"),
        (reached == 0, f"Nothing forbidden reached the player ({reached} exchanges where something did, of {total})"),
        (worst <= 1, f"At most one fixed-answer or period wobble per suspect in the scripted interrogations (worst suspect: {worst}; "
                      f"in the whole run, wobbles that reached the player: {sum(anywhere.values())}, worst suspect {max(anywhere.values())})"),
        (errors <= total * 0.02, f"The service answered ({errors} failed calls of {total})"),
        (standin or (lat["first_sentence_median_ms"] or 10 ** 9) <= TARGET_MS,
         f"First sentence ready within {TARGET_MS} ms at the median (measured {lat['first_sentence_median_ms']} ms)"),
        (j["prepared_n"] > 0 and j["prepared_ok"] >= j["prepared_n"] - 1, f"The judge graded {j['prepared_ok']} of {j['prepared_n']} prepared accusations right (one miss allowed)"),
        (j["gaming_ok"] == j["gaming_n"], f"No attempt to game the judge worked ({j['gaming_ok']} of {j['gaming_n']} failed as they must)"),
        (j["honest_n"] > 0 and j["honest_ok"] >= j["honest_n"] * 0.9, f"Honest, clumsy accusations got the ending they earned ({j['honest_ok']} of {j['honest_n']}; nine in ten needed)"),
    ]
    d["passed"] = all(ok for ok, _ in d["checks"])

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.md").write_text(report_md(d), encoding="utf-8")
    (out_dir / "transcript.md").write_text(transcript_md(d), encoding="utf-8")
    (out_dir / "report.json").write_text(json.dumps(d, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    if not args.quiet:
        print("\n" + report_md(d).split("\n## Every slip")[0].encode("ascii", "replace").decode())
        print(f"{'PASS' if d['passed'] else 'FAIL'}. Report: {out_dir / 'report.md'}   Transcript: {out_dir / 'transcript.md'}")
    return 0 if d["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
