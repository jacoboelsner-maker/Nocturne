"""Steam achievements: data/steam/achievements.json is the one list; the files a person uploads in
Steamworks, the lines for the game's settings file and the table in the guide are made from it.

    python -m tools.release.steam_achievements            write the files
    python -m tools.release.steam_achievements --check    change nothing; exit 1 if a file is stale or the list is faulty

Writes
  docs/release/steam/achievements-definitions.csv     one row per achievement, for Steamworks' bulk upload
  docs/release/steam/achievements-localization.csv    names and descriptions, English
  docs/release/steam/DefaultEngine.achievements.ini   the lines Unreal's Steam plugin wants, app id left blank
  docs/release/ACHIEVEMENTS.md                        only the table between the two marker lines

The CSV columns are Steamworks' own, read on 2026-12-20 from
https://partner.steamgames.com/doc/features/achievements/ach_guide . Nothing here talks to Steam.
A test (tests/test_achievements.py) fails when the list changes and these files are not written again.
Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "steam" / "achievements.json"
OUT = ROOT / "docs" / "release" / "steam"
DEFINITIONS = OUT / "achievements-definitions.csv"
LOCALIZATION = OUT / "achievements-localization.csv"
INI = OUT / "DefaultEngine.achievements.ini"
GUIDE = ROOT / "docs" / "release" / "ACHIEVEMENTS.md"
BEGIN, END = "<!-- achievements table: generated, do not edit -->", "<!-- end of achievements table -->"

FIELDS = ("api", "name", "description", "hidden", "rule", "icon")
API = re.compile(r"ACH_[A-Z0-9]+(_[A-Z0-9]+)*")
# Steam's own limit for a game that has not been through review is 100 achievements. The lengths are
# ours, not Steam's (its guide names none): short enough for one line in the Steam overlay's pop-up.
MOST, NAME_MAX, DESC_MAX = 100, 32, 80


def load(path: Path = SOURCE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["achievements"]


def faults(rows: list[dict]) -> list[str]:
    out = []
    if not 0 < len(rows) <= MOST:
        out.append(f"{len(rows)} achievements; Steam allows 1 to {MOST} before review")
    seen, names = set(), set()
    for r in rows:
        api = r.get("api", "?")
        if tuple(r) != FIELDS:
            out.append(f"{api}: fields must be exactly {', '.join(FIELDS)}")
            continue
        if not API.fullmatch(api):
            out.append(f"{api}: api name must be ACH_ and capitals, digits and single underscores")
        if api.upper() in seen:
            out.append(f"{api}: api name used twice")
        seen.add(api.upper())
        if r["name"].lower() in names:
            out.append(f"{api}: display name used twice")
        names.add(r["name"].lower())
        if not isinstance(r["hidden"], bool):
            out.append(f"{api}: hidden must be true or false")
        for key, most in (("name", NAME_MAX), ("description", DESC_MAX)):
            text = r[key]
            if not text or text != text.strip() or len(text) > most:
                out.append(f"{api}: {key} must be 1 to {most} characters with no space at either end")
            if not text.isascii() or "\n" in text or '"' in text:
                out.append(f"{api}: {key} must be plain ASCII on one line with no double quote")
        if not r["description"].endswith("."):
            out.append(f"{api}: description must end with a full stop")
        if not r["icon"] or not r["rule"]:
            out.append(f"{api}: needs a rule and an icon brief")
    return out


def _csv(header: list, rows: list) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def definitions(rows: list[dict]) -> str:
    return _csv(["api_name", "setid", "permission", "spoiler", "archived",
                 "progress_stat_name", "progress_stat_min", "progress_stat_max"],
                [[r["api"], "", "Client", "true" if r["hidden"] else "false", "false", "", "", ""] for r in rows])


def localization(rows: list[dict]) -> str:
    return _csv(["api_name", "field", "english"],
                [[r["api"], f, r[k]] for r in rows for f, k in (("name", "name"), ("description", "description"))])


def ini(rows: list[dict]) -> str:
    head = ("; Lines for Config/DefaultEngine.ini of the Unreal project. Generated from data/steam/achievements.json\n"
            "; by tools/release/steam_achievements.py. SteamDevAppId is the game's own number from Steamworks:\n"
            "; it does not exist until Jacob has registered the game. See docs/release/ACHIEVEMENTS.md.\n"
            "[OnlineSubsystem]\nDefaultPlatformService=Steam\n\n"
            "[OnlineSubsystemSteam]\nbEnabled=true\nSteamDevAppId=\n")
    return head + "".join(f"Achievement_{i}_Id={r['api']}\n" for i, r in enumerate(rows))


def table(rows: list[dict]) -> str:
    lines = ["| Name | What the player reads | Hidden until earned | Steam's name for it | Rule |", "|---|---|---|---|---|"]
    lines += [f"| {r['name']} | {r['description']} | {'yes' if r['hidden'] else 'no'} | `{r['api']}` | `{r['rule']}` |" for r in rows]
    return "\n".join(lines)


def guide(rows: list[dict], text: str) -> str:
    a, b = text.index(BEGIN) + len(BEGIN), text.index(END)
    return text[:a] + "\n" + table(rows) + "\n" + text[b:]


def outputs(rows: list[dict]) -> dict:
    out = {DEFINITIONS: definitions(rows), LOCALIZATION: localization(rows), INI: ini(rows)}
    if GUIDE.exists():
        out[GUIDE] = guide(rows, GUIDE.read_text(encoding="utf-8"))
    return out


def stale(rows: list[dict]) -> list[str]:
    return [str(p.relative_to(ROOT)) for p, text in outputs(rows).items()
            if not p.exists() or p.read_text(encoding="utf-8") != text]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check Nocturne's achievement list and write the files for Steamworks.")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    rows = load()
    bad = faults(rows)
    for b in bad:
        print("FAULT", b)
    if bad:
        return 1
    if args.check:
        old = stale(rows)
        for p in old:
            print("STALE", p, "(run python -m tools.release.steam_achievements)")
        return 1 if old else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for p, text in outputs(rows).items():
        p.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
