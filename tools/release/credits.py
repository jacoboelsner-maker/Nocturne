"""The credits file process: docs/CREDITS.md is the one list; everything else is made from it.

    python -m tools.release.credits            write the two release files
    python -m tools.release.credits --check    change nothing; exit 1 if a file is stale or a row is incomplete

Writes
  docs/release/credits_screen.txt         the words for the in-game credits screen
  docs/release/THIRD_PARTY_NOTICES.txt    the file that ships beside Nocturne.exe

Only the section "In the parlor now" (and any later "In ... now" section) and the section
"Engine, software and services" are credited. Assets that are installed but not placed are not.
A test (tests/test_release.py) fails when CREDITS.md changes and these files are not regenerated,
and when a row lacks what its licence demands. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs" / "CREDITS.md"
SCREEN = ROOT / "docs" / "release" / "credits_screen.txt"
NOTICES = ROOT / "docs" / "release" / "THIRD_PARTY_NOTICES.txt"

# Licence name as written in CREDITS.md -> (needs credit on screen, needs a full link, licence address)
LICENCES = {
    "CC BY 4.0": (True, True, "https://creativecommons.org/licenses/by/4.0/"),
    "Fab Standard (free)": (False, False, "https://www.fab.com/eula"),
    "Unreal Engine EULA": (True, False, "https://www.unrealengine.com/eula"),
    "MetaHuman licence (Unreal Engine EULA)": (True, False, "https://www.unrealengine.com/eula"),
    "PSF License": (False, False, "https://docs.python.org/3/license.html"),
    "MIT": (False, False, "https://opensource.org/license/mit"),
    "Apache-2.0": (False, False, "https://www.apache.org/licenses/LICENSE-2.0"),
    "MIT, BSD-3-Clause, Apache-2.0 or PSF-2.0 (each named in Helper/manifest.json)":
        (False, False, "full texts in the Helper/licenses folder beside the game"),
}
UNPLACED = "Installed, not placed yet"
SOURCED = "Sound sourced, not in the game yet"      # candidates the importer fetches; credited once placed
CHANGED = re.compile(r"recolou?r|tint|modif|retextur|edited|cut down", re.I)


def sections(text: str) -> dict[str, list[dict]]:
    """Every table in the file as a list of rows (dicts by lower-case header), keyed by its heading."""
    out: dict[str, list[dict]] = {}
    heading, header = "", None
    for line in text.splitlines():
        if line.startswith("## "):
            heading, header = line[3:].strip(), None
            continue
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        out.setdefault(heading, []).append(dict(zip(header, cells)))
    return out


def credited(secs: dict) -> tuple[list[dict], list[dict]]:
    assets = [r for h, rows in secs.items() if re.match(r"In .* now$", h) for r in rows]
    software = secs.get("Engine, software and services", [])
    return assets, software


def problems(secs: dict) -> list[str]:
    """What stops a release: an unknown licence, a missing author, or a missing link where one is owed."""
    bad = []
    assets, software = credited(secs)
    for r in assets:
        name = r.get("asset", "?")
        lic = r.get("licence", "")
        if lic not in LICENCES:
            bad.append(f"{name}: licence '{lic}' is not one this tool knows. Add it to LICENCES with its rules.")
            continue
        if not r.get("author"):
            bad.append(f"{name}: no author.")
        if LICENCES[lic][1] and not re.match(r"https://\S+$", r.get("link", "")):
            bad.append(f"{name}: {lic} needs the full link to the asset's page.")
    for r in software:
        name = r.get("name", "?")
        if r.get("licence", "") not in LICENCES:
            bad.append(f"{name}: licence '{r.get('licence', '')}' is not one this tool knows.")
        if not r.get("notice"):
            bad.append(f"{name}: no notice text.")
    for h, rows in secs.items():
        known = re.match(r"In .* now$", h) or h in (UNPLACED, SOURCED, "Engine, software and services")
        if not known and rows and "licence" in rows[0]:
            bad.append(f"Section '{h}' has licences but is not a section this tool credits. "
                       f"Name it 'In ... now', or teach credited() about it, so nothing in it is missed.")
    for h, rows in secs.items():
        for r in rows:
            for v in r.values():
                if re.search(r"\b(TBD|TODO)\b|\?\?", v):
                    bad.append(f"{r.get('asset') or r.get('name')}: unfinished entry in '{h}'.")
    return bad


def warnings(secs: dict) -> list[str]:
    """Not errors today, but each must be settled before a release build is cut."""
    out = []
    for r in secs.get(UNPLACED, []):
        if LICENCES.get(r.get("licence", ""), (False,))[0]:
            out.append(f"{r.get('asset')} ({r.get('author')}, {r.get('licence')}) is installed but not placed, so it is "
                       f"not credited. Before release, delete it from the project or confirm it is not in the build; "
                       f"if it is in the build it must be credited.")
    return out


def ships(row: dict) -> bool:
    return row.get("ships", "yes").lower().startswith("yes")


def screen_text(secs: dict) -> str:
    assets, software = credited(secs)
    out = ["NOCTURNE", "", "THIRD-PARTY ASSETS", ""]
    owed = [r for r in assets if LICENCES[r["licence"]][0]]
    for r in sorted(owed, key=lambda r: r["author"].lower()):
        changed = ", modified" if CHANGED.search(r.get("used for", "")) else ""
        out.append(f"\"{r['asset']}\" by {r['author']}")
        out.append(f"    {r['licence']}{changed}. {r['link']}")
    if owed:
        out += ["", "CC BY 4.0 licence: " + LICENCES["CC BY 4.0"][2], ""]
    thanks = sorted({r["author"] for r in assets if not LICENCES[r["licence"]][0]}, key=str.lower)
    if thanks:
        out += ["With assets from Fab by", "    " + ", ".join(thanks), ""]
    for r in software:
        if ships(r) and LICENCES[r["licence"]][0]:
            out += [r["notice"], ""]
    return "\n".join(out).rstrip() + "\n"


def notices_text(secs: dict) -> str:
    assets, software = credited(secs)
    out = ["Nocturne: third-party notices", "=" * 29, "",
           "This file is generated from docs/CREDITS.md by tools/release/credits.py. Do not edit it by hand.", ""]
    for r in software:
        if ships(r):
            out += [r["name"] + " (" + r["owner"] + ")", "    Licence: " + r["licence"] + ", " + LICENCES[r["licence"]][2],
                    "    " + r["notice"], ""]
    out += ["Assets", "-" * 6, ""]
    for r in sorted(assets, key=lambda r: r["asset"].lower()):
        changed = " Modified for Nocturne." if CHANGED.search(r.get("used for", "")) else ""
        out += [r["asset"], "    By " + r["author"] + ". Licence: " + r["licence"] + ", " + LICENCES[r["licence"]][2],
                "    Source: " + r["link"] + "." + changed, ""]
    return "\n".join(out).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    secs = sections(SOURCE.read_text(encoding="utf-8"))
    bad = problems(secs)
    for b in bad:
        print("PROBLEM:", b)
    for w in warnings(secs):
        print("BEFORE RELEASE:", w)
    want = {SCREEN: screen_text(secs) if not bad else None, NOTICES: notices_text(secs) if not bad else None}
    if bad:
        return 1
    stale = [p for p, text in want.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    if args.check:
        for p in stale:
            print("STALE:", p.relative_to(ROOT), "- run python -m tools.release.credits")
        return 1 if stale else 0
    for p, text in want.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", p.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
