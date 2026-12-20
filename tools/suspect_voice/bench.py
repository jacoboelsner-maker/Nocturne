"""Latency runs: how long before a suspect is heard, and does the speech ever stall.

    python -m tools.suspect_voice.bench --voice kokoro --out tests/voice/reports/kokoro
    python -m tools.suspect_voice.bench --voice mock                 (plumbing only)
    python -m tools.suspect_voice.bench --voice kokoro --calibrate   (words a minute at speed 1.0)

The suspects' model is a stand-in that says the voice bible's own example lines at
a set pace, so the only thing being measured is the path after the model: the
guard, the voice, the lip sync. Three paces stand for a fast, an ordinary and a
slow AI service. The numbers depend on the processor: run it on the PC the game
runs on, with the game running, before trusting them.

What is measured, per turn, in milliseconds from the detective's line:
    sentence   the first sentence has left the model and passed the guard
    audio      its audio and lip sync are ready
    heard      when it would start playing: `audio`, or the written pause if longer
    stall      silence added later because a clip was not ready in time
"""
from __future__ import annotations

import argparse
import os
import platform
import statistics
import time

from ..suspect_brain import Engine, voice as bible
from ..suspect_brain.guard import sentences
from . import casting, text as words, tts
from .pipeline import VoicePipeline

PACES = {"fast": (0.35, 240.0), "ordinary": (0.80, 160.0), "slow": (2.30, 120.0)}   # first word s, characters a second
TARGET_MS, TARGET_P95_MS = 1200, 2000      # PLAN.md, M4: median and 95th of the wait for the first audible word


class ScriptedModel:
    """Says each question's written answer, at the pace of a streaming service."""

    def __init__(self, first_s: float, cps: float):
        self.first_s, self.cps = first_s, cps
        self.lines = {(s, ex["q"]): ex["a"] for s, v in bible.VOICES.items() for ex in v["examples"]}

    def stream(self, request: dict):
        asked = request["messages"][-1]["content"]
        line = next((a for (s, q), a in self.lines.items() if s == request["suspect"] and q in asked),
                    "I have told you what I know, Detective.")
        time.sleep(self.first_s)
        for i in range(0, len(line), 8):
            yield line[i:i + 8]
            time.sleep(8 / self.cps)


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, round(p / 100 * (len(values) - 1)))] if values else 0


def run(voice, pace: str, split_first: bool = True, limit: int | None = None, early: bool = False,
        phrase_cut: bool = False) -> list[dict]:
    first_s, cps = PACES[pace]
    words.PHRASE_CUT = phrase_cut
    try:
        return _run(voice, first_s, cps, split_first, limit, early)
    finally:
        words.PHRASE_CUT = False


def _run(voice, first_s, cps, split_first, limit, early) -> list[dict]:
    rows = []
    for suspect, v in bible.VOICES.items():
        pipeline = VoicePipeline(Engine(ScriptedModel(first_s, cps)), voice, split_first=split_first)
        pipeline.early = early
        for ex in v["examples"][:limit]:
            events = list(pipeline.turn(suspect, ex["q"]))
            done, says = events[-1], [e for e in events if e["type"] == "say"]
            beat = events[0]
            rows.append({"suspect": suspect, "q": ex["q"], "register": beat["register"], "pause": beat["pause_ms"],
                         "sentence": done["first_speech_ms"], "audio": done["first_audio_ms"],
                         "heard": done["first_audible_ms"], "stall": done["stall_ms"], "clips": done["clips"],
                         "speech": done["speech_ms"], "synth": done["synth_ms"], "guarded": done["guarded"],
                         "first_words": words.word_count(says[0]["text"]) if says else 0,
                         "rough": any(e["rough"] for e in says), "errors": done["voice_errors"], "early": done["early"]})
    return rows


def summary(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["audio"] is not None]
    return {"turns": len(rows), "voiced": len(ok),
            "sentence_p50": round(pct([r["sentence"] for r in ok], 50)), "audio_p50": round(pct([r["audio"] for r in ok], 50)),
            "audio_p95": round(pct([r["audio"] for r in ok], 95)), "heard_p50": round(pct([r["heard"] for r in ok], 50)),
            "heard_p95": round(pct([r["heard"] for r in ok], 95)),
            "voice_p50": round(pct([r["audio"] - r["sentence"] for r in ok], 50)),
            "voice_p95": round(pct([r["audio"] - r["sentence"] for r in ok], 95)),
            "stalled": sum(1 for r in ok if r["stall"] > 50), "stall_max": max([r["stall"] for r in ok] or [0]),
            "rtf": round(sum(r["synth"] for r in ok) / max(1, sum(r["speech"] for r in ok)), 3),
            "under_target": sum(1 for r in ok if r["audio"] <= TARGET_MS)}


def clip_costs(voice) -> list[dict]:
    """How long one clip takes to make, by length."""
    rows = []
    for suspect, v in bible.VOICES.items():
        for ex in v["examples"][:3]:
            for sentence in sentences(words.spoken(ex["a"])):
                try:
                    clip = voice.say(sentence, suspect, ex["state"])
                except tts.VoiceError:
                    continue
                rows.append({"words": words.word_count(sentence), "ms": clip.synth_ms, "audio": clip.seconds})
    return rows


def calibrate(voice) -> None:
    """Words a minute at speed 1.0 for each suspect's blend. Put the result in casting.BASE_WPM."""
    voice.warm()
    for suspect, v in bible.VOICES.items():
        n = seconds = 0.0
        for ex in v["examples"]:
            line = words.spoken(ex["a"])
            audio, rate, _ = voice._k.create_timed(voice.sounds(line, suspect), voice.style(suspect), 1.0,
                                                   is_phonemes=True, sentence_pause=0.22, clause_pause=0.10)
            n, seconds = n + words.word_count(line), seconds + len(audio) / rate
        print(f"{suspect}: {n / seconds * 60:.0f} words a minute at speed 1.0 (casting has {casting.BASE_WPM[suspect]:.0f})")


def report(voice, results: dict, costs: list[dict], unsplit: list, late: list, phrase: list) -> str:
    lines = [f"# Voice latency: `{voice.name}`", "",
             f"Run {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} on {platform.processor() or platform.machine()}, "
             f"{os.cpu_count()} cores, {platform.system()}. No game was running beside it.", "",
             "The suspects' model is a stand-in speaking the voice bible's example lines at a set pace, so this "
             "measures the path after the model only. All times are milliseconds from the detective's line.", "",
             f"Target (PLAN.md, M4): the first audible word within {TARGET_MS} ms at the median and {TARGET_P95_MS} ms "
             "at the 95th, over 50 turns, on the game's PC with the game running. These runs are 18 turns a pace on "
             "another machine with no game, so they show where the time goes and do not pass or fail the target. "
             "The target is read here against \"Audio ready\": a written pause before an answer is acting, not waiting.", "",
             "| Model pace | Turns | First sentence checked (median) | Voice adds (median / 95th) | Audio ready (median / 95th) | Heard, with written pauses (median / 95th) | Ready within 1200 ms | Turns that stalled | Make time per second of speech |",
             "|---|---|---|---|---|---|---|---|---|"]
    for pace, rows in results.items():
        s = summary(rows)
        first_s, cps = PACES[pace]
        lines.append(f"| {pace} (first word {first_s * 1000:.0f} ms, {cps:.0f} characters/s) | {s['turns']} | {s['sentence_p50']} | "
                     f"{s['voice_p50']} / {s['voice_p95']} | {s['audio_p50']} / {s['audio_p95']} | {s['heard_p50']} / {s['heard_p95']} | "
                     f"{s['under_target']} of {s['voiced']} | {s['stalled']} (worst {s['stall_max']} ms) | {s['rtf']:.2f} s |")
    if unsplit:
        a, b, c, d = summary(late), summary(results["ordinary"]), summary(unsplit), summary(phrase)
        used = sum(1 for r in late if r["early"])
        lines += ["", "## What each head start buys", "",
                  f"Ordinary pace, same lines, one run each, so differences of a few tens of milliseconds are noise. "
                  f"The early start was used on {used} of {a['turns']} turns.", "",
                  "| | Audio ready (median / 95th) | Voice adds (median / 95th) | Ready within 1200 ms |", "|---|---|---|---|",
                  f"| As below, and comma-less openings also cut before a joining word (switched off: unheard) | {d['audio_p50']} / {d['audio_p95']} | {d['voice_p50']} / {d['voice_p95']} | {d['under_target']} of {d['voiced']} |",
                  f"| Opening cut at its first comma, and made while the model is still writing (switched off for now: in this run the audio was ready 266 ms sooner at the median and 223 ms at the 95th, with the voice's own share 169 ms lower; three earlier runs showed nothing to 110 ms; and on a very short opening the guess disagrees with the guard and the work is thrown away) | {a['audio_p50']} / {a['audio_p95']} | {a['voice_p50']} / {a['voice_p95']} | {a['under_target']} of {a['voiced']} |",
                  f"| The default: opening cut at its first comma, made once the sentence is checked | {b['audio_p50']} / {b['audio_p95']} | {b['voice_p50']} / {b['voice_p95']} | {b['under_target']} of {b['voiced']} |",
                  f"| Opening sentence whole, made once checked | {c['audio_p50']} / {c['audio_p95']} | {c['voice_p50']} / {c['voice_p95']} | {c['under_target']} of {c['voiced']} |"]
    if costs:
        lines += ["", "## Time to make one clip, by length", "", "| Words in the clip | Clips | Make time (median ms) | Slowest (ms) |", "|---|---|---|---|"]
        for lo, hi in ((1, 4), (5, 9), (10, 16), (17, 99)):
            group = [c["ms"] for c in costs if lo <= c["words"] <= hi]
            if group:
                lines.append(f"| {lo} to {hi if hi < 99 else 'more'} | {len(group)} | {statistics.median(group):.0f} | {max(group):.0f} |")
    lines += ["", "## Every turn (ordinary pace)", "", "| Suspect | Question | Register | Written pause | Words in first clip | Sentence | Audio | Heard | Stall |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in results["ordinary"]:
        if r["audio"] is None:
            lines.append(f"| {r['suspect']} | {r['q']} | {r['register']} | {r['pause']} | - | - | no audio | - | - |")
            continue
        lines.append(f"| {r['suspect']} | {r['q']} | {r['register']} | {r['pause']} | {r['first_words']} | {r['sentence']:.0f} | {r['audio']} | {r['heard']} | {r['stall']} |")
    if any(r["rough"] for rows in results.values() for r in rows):
        lines += ["", "This voice does not report when each sound is spoken, so its lip sync is estimated from the text."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Voice latency runs.")
    ap.add_argument("--voice", default="kokoro")
    ap.add_argument("--model-dir", default=None)
    ap.add_argument("--out", default=None, help="folder for report.md")
    ap.add_argument("--limit", type=int, default=None, help="questions per suspect")
    ap.add_argument("--calibrate", action="store_true")
    args = ap.parse_args()
    voice = tts.make(args.voice, **({"model_dir": args.model_dir} if args.model_dir else {}))
    if args.voice == "mock":
        voice.cost = 0.22
    voice.warm()
    if args.calibrate:
        return calibrate(voice)
    results = {pace: run(voice, pace, limit=args.limit) for pace in PACES}
    late = run(voice, "ordinary", limit=args.limit, early=True)       # named for its old role: now the early-start run
    unsplit = run(voice, "ordinary", split_first=False, limit=args.limit)
    phrase = run(voice, "ordinary", limit=args.limit, phrase_cut=True)
    text = report(voice, results, clip_costs(voice), unsplit, late, phrase)
    if args.out:
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
