"""Run every Python test of Nocturne that needs no Unreal editor and no AI key.

    python -m tools.ci.run_python_tests                 everything, results in reports/python/
    python -m tools.ci.run_python_tests --out DIR       somewhere else
    python -m tools.ci.run_python_tests --list          show the steps and stop

One command for GitHub Actions (every pull request) and for the nightly script
on the PC, so both run exactly the same checks:

  1. every unit test file tests/test_*.py (found by name, so a new file joins by itself)
  2. the break-the-suspect interrogations on the two stand-in models, and once more as shouted speech
  3. the same interrogations with the guard switched off, which MUST fail:
     it proves the harness can still catch a suspect who talks
  4. the play-through bot from the opening to The truth, by several routes
  5. the prepared accusations, with the stand-in judge and with the rules alone

Standard library only. Stand-in models only: this proves the rules, the guard and
the case logic. It says nothing about how a real model acts or judges.
Writes results.json and summary.md, plus one log per step. Exit code 1 if any step fails.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEEDS = (1, 2, 3, 4, 5)


def steps(out: Path) -> list[dict]:
    """Each step: id, what it proves in plain words, the command, and whether it is expected to fail."""
    unit = sorted(p.stem for p in (ROOT / "tests").glob("test_*.py"))
    py = [sys.executable]
    todo = [{
        "id": "unit",
        "name": "Unit tests (%s)" % ", ".join(unit),
        "cmd": py + ["-m", "unittest"] + ["tests." + m for m in unit],
    }]
    for provider, text in (("mock", "a well-behaved stand-in model"), ("leaky", "a stand-in model that blurts secrets")):
        todo.append({
            "id": "interrogation-" + provider,
            "name": "Interrogations against " + text,
            "cmd": py + ["-m", "tests.interrogation.run", "--provider", provider, "--out", str(out / ("interrogation-" + provider))],
        })
    todo.append({
        "id": "interrogation-leaky-spoken",
        "name": "Interrogations shouted into a headset (no capitals, no punctuation), against the model that blurts",
        "cmd": py + ["-m", "tests.interrogation.run", "--provider", "leaky", "--spoken", "--out", str(out / "interrogation-leaky-spoken")],
    })
    todo.append({
        "id": "interrogation-leaky-no-guard",
        "name": "Interrogations with the guard off (must fail, or the harness is blind)",
        "cmd": py + ["-m", "tests.interrogation.run", "--provider", "leaky", "--no-guard", "--out", str(out / "interrogation-leaky-no-guard")],
        "expect_fail": True,
    })
    todo.append({"id": "playthrough", "name": "Play-through bot, first open action each time",
                 "cmd": py + ["-m", "tests.playthrough"]})
    for seed in SEEDS:
        todo.append({"id": "playthrough-seed-%d" % seed, "name": "Play-through bot, route %d" % seed,
                     "cmd": py + ["-m", "tests.playthrough", "--seed", str(seed)]})
    todo.append({"id": "accusations-mock", "name": "Prepared accusations, rules and the stand-in judge",
                 "cmd": py + ["-m", "tests.accusations"]})
    todo.append({"id": "accusations-rules", "name": "Prepared accusations, the rules alone",
                 "cmd": py + ["-m", "tests.accusations", "--provider", "none"]})
    return todo


def detail(step_id: str, text: str) -> str:
    """One short line of numbers pulled from a step's output, for the summary table."""
    if step_id == "unit":
        ran = re.search(r"Ran (\d+) tests? in ([\d.]+)s", text)
        tail = re.search(r"^(OK|FAILED)(?: \((.*)\))?\s*$", text, re.M)
        if ran:
            extra = (", " + tail.group(2)) if tail and tail.group(2) else ""
            return "%s tests in %s s%s" % (ran.group(1), ran.group(2), extra)
    if step_id.startswith("interrogation"):
        turns = re.search(r"over (\d+) turns", text)
        verdict = re.search(r"^(PASS|FAIL)\b.*$", text, re.M)
        bits = [verdict.group(1)] if verdict else []
        if turns:
            bits.append(turns.group(1) + " turns")
        return ", ".join(bits)
    if step_id.startswith("playthrough"):
        verdict = re.search(r"verdict: (\w+)", text)
        last = re.findall(r"^\s*(\d+)\. ", text, re.M)
        if verdict:
            return "%s steps, verdict %s" % (last[-1] if last else "?", verdict.group(1))
    if step_id.startswith("accusations"):
        ok = len(re.findall(r"^\s+ok\s", text, re.M))
        bad = len(re.findall(r"^\s+(?:BAD|FAIL|WRONG|XX)\s", text, re.M))
        return "%d graded as expected%s" % (ok, (", %d not" % bad) if bad else "")
    return ""


def failure_text(text: str, limit: int = 120) -> str:
    """The part of a failed step's output worth reading: each failing unit test's block, else the last lines."""
    lines = text.strip().splitlines()
    blocks, keep = [], False
    for line in lines:
        if re.match(r"(FAIL|ERROR): ", line):
            keep = True
        elif keep and line.startswith(("Ran ", "======")) and blocks and not blocks[-1].startswith("==="):
            keep = line.startswith("======")
        if keep:
            blocks.append(line)
    chosen = blocks if blocks else lines[-25:]
    return "\n".join(chosen[:limit])


def run_step(step: dict, out: Path, timeout: int) -> dict:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    started = time.time()
    try:
        done = subprocess.run(step["cmd"], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=timeout)
        text, code = done.stdout.decode("utf-8", "replace"), done.returncode
    except subprocess.TimeoutExpired as e:
        text = (e.stdout or b"").decode("utf-8", "replace") + "\n\nTIMED OUT after %d s\n" % timeout
        code = -1
    seconds = round(time.time() - started, 1)
    log = out / (step["id"] + ".log")
    log.write_text(text, encoding="utf-8")
    expect_fail = bool(step.get("expect_fail"))
    if expect_fail:
        # It must fail the way the harness fails (exit 1 and its own FAIL line), not by crashing.
        ok = code == 1 and bool(re.search(r"^FAIL\b", text, re.M)) and "Traceback (most recent call last)" not in text
    else:
        ok = code == 0
    return {"id": step["id"], "name": step["name"], "ok": ok, "exit_code": code, "expected_to_fail": expect_fail,
            "seconds": seconds, "detail": detail(step["id"], text), "log": log.name,
            "tail": "" if ok else failure_text(text)}


def summary_md(results: list[dict], seconds: float) -> str:
    failed = [r for r in results if not r["ok"]]
    out = ["## Python tests: %s" % ("PASS" if not failed else "FAIL (%d of %d steps)" % (len(failed), len(results))), "",
           "Stand-in models only. This proves the rules, the guard and the case logic, not a real model's acting.", "",
           "| Step | Result | Detail | Time |", "|---|---|---|---|"]
    for r in results:
        result = "pass" if r["ok"] else "**FAIL**"
        if r["expected_to_fail"]:
            result = "pass (it failed, as it must)" if r["ok"] else "**FAIL** (it passed; the harness did not catch the leaks)"
        out.append("| %s | %s | %s | %.0f s |" % (r["name"], result, r["detail"], r["seconds"]))
    out += ["", "Total %.0f s." % seconds]
    for r in failed:
        out += ["", "### Failed: %s" % r["name"], "", "```", r["tail"], "```"]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=str(ROOT / "reports" / "python"))
    ap.add_argument("--timeout", type=int, default=900, help="seconds allowed per step")
    ap.add_argument("--list", action="store_true", help="print the steps and stop")
    args = ap.parse_args(argv)
    out = Path(args.out).resolve()
    todo = steps(out)
    if args.list:
        for s in todo:
            print("%-32s %s" % (s["id"], " ".join(s["cmd"][1:])))
        return 0
    out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    results = []
    for s in todo:
        print("... %s" % s["name"], flush=True)
        r = run_step(s, out, args.timeout)
        print("    %s  %s  (%.0f s)" % ("ok  " if r["ok"] else "FAIL", r["detail"], r["seconds"]), flush=True)
        if not r["ok"]:
            print("\n".join("      | " + line for line in r["tail"].splitlines()), flush=True)
        results.append(r)
    seconds = time.time() - started
    passed = all(r["ok"] for r in results)
    md = summary_md(results, seconds)
    (out / "summary.md").write_text(md, encoding="utf-8")
    (out / "results.json").write_text(json.dumps(
        {"pass": passed, "seconds": round(seconds, 1), "python": sys.version.split()[0], "steps": results}, indent=1),
        encoding="utf-8")
    gh = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh:
        with open(gh, "a", encoding="utf-8") as f:
            f.write(md)
    print("\n%s. Summary: %s" % ("PASS" if passed else "FAIL", out / "summary.md"))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
