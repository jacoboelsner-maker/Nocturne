"""Which of the models the game knows can play a suspect on this PC, and what each costs
the graphics card. For the PC only: it needs Ollama and the models.

    python -m tests.model_ladder                  every model already downloaded, quick pass each
    python -m tests.model_ladder --full           the whole benchmark for each (much longer)
    python -m tests.model_ladder --models gemma4:e4b gemma4:e2b
    python -m tests.model_ladder --dry            on the stand-in, to check the script itself

For each model in turn it runs `tests.live_benchmark` (the interrogations, the awkward
players, the judge, the first-word timings), then asks Ollama how much graphics memory the
model holds, then unloads it. Nothing is downloaded: a model that is not on the PC is
listed as not there (`ollama pull <name>` first). Close the game and the editor before
running it: the timings are of the model alone.

Output: tests/reports/live/ladder-<time>/ladder.md, and each model's own report beside it.
The table is what the figures in tools/suspect_brain/providers/ollama.py (MODELS) wait for.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from unittest import mock

from tests import live_benchmark
from tools.suspect_brain.providers.ollama import MODELS, OllamaProvider, _full


def held_gb(provider, model: str) -> float | None:
    """Gigabytes of graphics memory Ollama says this model holds now."""
    try:
        for m in provider._json("/api/ps").get("models", []):
            if _full(str(m.get("name") or m.get("model") or "")) == _full(model):
                return round(float(m.get("size_vram") or 0) / 2 ** 30, 2)
    except Exception:
        pass
    return None


def one(model: str, out: Path, full: bool, dry: bool) -> dict:
    row = {"model": model, "there": True, "passed": None, "first_sentence_ms": None, "vram_gb": None, "failed": []}
    args = ["--provider", "mock" if dry else "local", "--out", str(out), "--quiet"] + (["--full"] if full else [])
    with mock.patch.dict(os.environ, {"NOCTURNE_OLLAMA_MODEL": model}):
        code = live_benchmark.main(args)
        if not dry:
            probe = OllamaProvider(model=model)
            row["vram_gb"] = held_gb(probe, model)
            probe.unload()
            if probe._unloading is not None:
                probe._unloading.join(60)
    try:
        d = json.loads((out / "report.json").read_text(encoding="utf-8"))
        row["passed"] = bool(d.get("passed"))
        row["first_sentence_ms"] = (d.get("latency") or {}).get("first_sentence_median_ms")
        row["failed"] = [said for ok, said in d.get("checks", []) if not ok]
    except (OSError, ValueError):
        row["failed"] = [f"the benchmark wrote no report (exit code {code})"]
        row["passed"] = False
    return row


def table(rows: list) -> str:
    out = ["# The models, on this PC", "",
           "| Model | On this PC | Passed the benchmark | First sentence, median ms | Graphics memory held, GB | Figure in the game, GB |",
           "|---|---|---|---|---|---|"]
    known = {m["id"]: m["vram_gb"] for m in MODELS}
    for r in rows:
        yes = {True: "yes", False: "NO", None: "-"}[r["passed"]]
        out.append(f"| {r['model']} | {'yes' if r['there'] else 'not downloaded'} | {yes} | {r['first_sentence_ms'] or '-'} | "
                   f"{r['vram_gb'] if r['vram_gb'] is not None else '-'} | {known.get(r['model'], '-')} |")
    out.append("")
    for r in rows:
        for said in r["failed"]:
            out.append(f"- {r['model']}: {said}")
    good = [r["model"] for r in rows if r["passed"]]
    out += ["", ("Smallest model that passed: " + good[-1] + ". Largest: " + good[0] + ".") if good else
            "No model passed. See each model's report.md."]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Nocturne's benchmark on each local model in turn.")
    ap.add_argument("--models", nargs="*", default=[m["id"] for m in MODELS])
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--dry", action="store_true", help="the stand-in model, to check the script")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out or f"tests/reports/live/ladder-{time.strftime('%Y%m%d-%H%M%S')}")
    have = None
    if not args.dry:
        try:
            have = {_full(str(m.get("name") or "")) for m in OllamaProvider()._json("/api/tags").get("models", [])}
        except Exception as e:
            print(f"Ollama is not answering on this PC ({type(e).__name__}). Start it and run this again.")
            return 2
    rows = []
    for model in args.models:
        if have is not None and _full(model) not in have:
            rows.append({"model": model, "there": False, "passed": None, "first_sentence_ms": None, "vram_gb": None, "failed": []})
            print(f"{model}: not downloaded (ollama pull {model})")
            continue
        print(f"{model}: running the benchmark...", flush=True)
        rows.append(one(model, out / model.replace(":", "-"), args.full, args.dry))
    out.mkdir(parents=True, exist_ok=True)
    (out / "ladder.md").write_text(table(rows), encoding="utf-8")
    (out / "ladder.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("\n" + table(rows) + f"\n\nWritten to {out / 'ladder.md'}")
    ran = [r for r in rows if r["there"]]
    return 0 if ran and all(r["passed"] for r in ran) else 1


if __name__ == "__main__":
    sys.exit(main())
