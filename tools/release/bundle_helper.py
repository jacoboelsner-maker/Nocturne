"""Puts the conversation helper, with its own Python, beside the packaged game (decision D20).

    python -m tools.release.bundle_helper --out builds\\Windows-Shipping\\Windows

After it runs, the folder holds:

    Nocturne.exe                  (the packaged game, already there)
    Play Nocturne.cmd             what the player starts
    Report a problem.cmd          gathers logs and crash files into a zip for the player to send
    Helper\\python\\              Python itself, from the Python Software Foundation's own package
    Helper\\app\\                 tools/suspect_brain and the launcher
    Helper\\site\\                Anthropic's SDK and what it needs (the Claude route)
    Helper\\licenses\\            the licence of everything in Helper
    Helper\\manifest.json         exactly what went in
    THIRD_PARTY_NOTICES.txt       every asset, author, licence and source (docs/release)
    Licenses\\Fonts\\              the licence text of each typeface the game draws with

Nothing is installed on the build PC or the player's PC: Python comes as an archive that is
unpacked into the game's folder, and that copy looks nowhere else for code.

Every downloaded file is pinned by SHA-256 (the Python archive below, the SDK files in
helper_packages.json) and refused if it differs. Downloads are kept in builds\\.helper-cache,
so the second run needs no network. Runs on any Python 3.10 or newer, on any system; the one
step that needs Windows (compiling ahead, so the game starts faster) is skipped elsewhere.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[2]

# The official "python" package on nuget.org, published by the Python Software Foundation:
# the same programs as the python.org installer, as a plain archive.
PYTHON_VERSION = "3.14.11"
PYTHON_URL = f"https://api.nuget.org/v3-flatcontainer/python/{PYTHON_VERSION}/python.{PYTHON_VERSION}.nupkg"
PYTHON_SHA256 = "8a4fa1ea5416120d30b6488ac4757cd0ccca3f132e3b7da22d696ccad30090ae"

# Parts of Python the helper never uses: the installer tools, the editor, headers, self-tests.
PYTHON_SKIP_DIRS = (
    "Lib/site-packages/", "Lib/ensurepip/", "Lib/venv/", "Lib/idlelib/", "Lib/tkinter/", "Lib/turtledemo/",
    "Lib/test/", "Lib/pydoc_data/", "Lib/__phello__/", "include/", "libs/", "Scripts/", "tcl/",
)


CMD = '@echo off\r\nstart "" "%~dp0Helper\\python\\pythonw.exe" "%~dp0Helper\\app\\launch.py" %*\r\n'
# Gathers logs and crash files into one zip on the Desktop, for the player to look at and send (bug_report.py).
# A window stays open (python.exe, not pythonw) so the player reads where the zip went.
REPORT_CMD = ('@echo off\r\ntitle Nocturne: report a problem\r\n'
              '"%~dp0Helper\\python\\python.exe" "%~dp0Helper\\app\\report.py" %*\r\necho.\r\npause\r\n')

README = """This folder is part of Nocturne. Please keep it beside Nocturne.exe.

It holds the game's conversation logic and the copy of Python that runs it. It is started
by "Play Nocturne.cmd" (or by the store's Play button) and stops when the game closes.
Nothing here is installed on your PC.

If the suspects do not answer, the helper's notes are in
  %LOCALAPPDATA%\\Nocturne\\helper.log
They never contain your AI key.

If something goes wrong, "Report a problem.cmd" beside the game gathers those notes and any
crash files into one zip on your Desktop. It sends nothing: you look inside, then send it.

Licences of everything in this folder: the "licenses" folder.
"""


MARKER = ".made-by-bundle-helper"
# Written beside the helper's code. Where the helper finds it, the doors that exist for tests (/give, --test,
# --stub) do not open (tools/suspect_brain/server.py, RELEASED).
RELEASED_MARK = "RELEASED"
# A line of code that must not reach a player carries these words, and the bundle is refused while any file
# of it does. (Written in two halves so that this file never carries them itself.)
NOT_FOR_PLAYERS = "REMOVE BEFORE" + " RELEASE"


class BundleError(Exception):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(url: str, want: str, cache: Path, name: str, offline: bool = False) -> Path:
    """A pinned file from the cache, downloading it once. Anything with another hash is refused."""
    path = cache / name
    if path.is_file() and sha256(path) == want:
        return path
    if offline:
        raise BundleError(f"{name} is not in {cache} and --offline was given.")
    if not url.startswith("https://"):
        raise BundleError(f"Refusing a download that is not HTTPS: {url}")
    cache.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "nocturne-build"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(part, "wb") as f:
        shutil.copyfileobj(resp, f)
    got = sha256(part)
    if got != want:
        part.unlink()
        raise BundleError(f"{name}: the download's SHA-256 is {got}, expected {want}. Nothing was used.")
    os.replace(part, path)
    return path


def safe_target(root: Path, rel: str) -> Path:
    """Where an archive entry lands, refusing any name that would leave the folder."""
    p = PurePosixPath(rel.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or (p.parts and ":" in p.parts[0]):
        raise BundleError(f"An archive holds an unsafe file name: {rel}")
    return root.joinpath(*p.parts)


def unpack_python(archive: Path, dest: Path) -> dict:
    kept = skipped = 0
    dll = None
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir() or not info.filename.startswith("tools/"):
                continue
            rel = info.filename[len("tools/"):]
            if rel.startswith(PYTHON_SKIP_DIRS) or "/__pycache__/" in rel:
                skipped += 1
                continue
            target = safe_target(dest, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
            kept += 1
            name = rel.lower()
            if "/" not in rel and name.startswith("python3") and name.endswith(".dll") and name != "python3.dll":
                dll = rel
    for must in ("python.exe", "pythonw.exe", "LICENSE.txt"):
        if not (dest / must).is_file():
            raise BundleError(f"The Python archive has no {must}; is it the right file?")
    if not dll:
        raise BundleError("The Python archive has no python3XX.dll; is it the right file?")
    # This file makes the copy self-contained: it lists the only places Python may load code
    # from, and switches off every setting, registry entry and folder of the PC it runs on.
    pth = dest / (Path(dll).stem + "._pth")
    pth.write_text("Lib\nDLLs\n..\\app\n..\\site\n", encoding="ascii", newline="\r\n")
    return {"files": kept, "left_out": skipped, "pth": pth.name}


BODY_FILES = ("__init__.py", "body.py", "casting.py", "face.py", "visemes.py")


def copy_app(dest: Path) -> int:
    src = REPO / "tools" / "suspect_brain"
    n = 0
    for f in sorted(src.rglob("*.py")):
        if "__pycache__" in f.parts:
            continue
        target = dest / "tools" / "suspect_brain" / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        n += 1
    # The helper's routes for spoken questions (tools/suspect_ear; standard library only). Its two packages and the
    # speech model are not in the bundle yet (TASKS EAR-6): without them it answers "type", with a line saying why.
    ear = REPO / "tools" / "suspect_ear"
    for f in sorted(ear.rglob("*.py")):
        if "__pycache__" in f.parts:
            continue
        target = dest / "tools" / "suspect_ear" / f.relative_to(ear)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        n += 1
    # The suspects' bodies (tools/suspect_brain/body_door.py) are made by tools/suspect_voice/body.py: it and the
    # three files it reads, and nothing of the voice itself (no server, no text to speech).
    voice = REPO / "tools" / "suspect_voice"
    for f in [voice / n for n in BODY_FILES]:
        target = dest / "tools" / "suspect_voice" / f.relative_to(voice)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        n += 1
    # The helper reads the written story (notebook lines, the three teaching lines): tools/story and its data.
    story = [REPO / "tools" / "story" / "__init__.py"] + sorted((REPO / "data" / "story").glob("*.json"))
    # ... and the light and the air of the night (tools/suspect_brain/atmosphere.py): data/night.
    story += sorted((REPO / "data" / "night").glob("*.json"))
    for f in story:
        target = dest / f.relative_to(REPO)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    shutil.copyfile(Path(__file__).with_name("helper_launch.py"), dest / "launch.py")
    shutil.copyfile(Path(__file__).with_name("bug_report.py"), dest / "report.py")
    (dest / RELEASED_MARK).write_text("This is the released game: the helper's test doors stay shut here.\n", encoding="ascii")
    held_back = not_for_players(dest)
    if held_back:
        raise BundleError("Code marked \"" + NOT_FOR_PLAYERS + "\" would ship: " + "; ".join(held_back)
                          + ". Take those lines out, then build again.")
    return n + len(story) + 2


def not_for_players(folder: Path) -> list:
    """Every line under `folder` that is marked as not for players, as "file:line"."""
    found = []
    for f in sorted(folder.rglob("*")):
        if f.suffix.lower() not in (".py", ".json", ".cmd", ".txt", ".ps1") or not f.is_file():
            continue
        for n, text in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if NOT_FOR_PLAYERS in text.upper():
                found.append(f"{f.relative_to(folder).as_posix()}:{n}")
    return found


def load_packages() -> dict:
    return json.loads(Path(__file__).with_name("helper_packages.json").read_text(encoding="utf-8"))


def unpack_wheel(wheel: Path, site: Path, licenses: Path, name: str, licence: str) -> int:
    """Unpacks one library, and its licence files into licenses/<name>. A library with no
    licence file, or one that names another licence than helper_packages.json, stops the build."""
    n = found = 0
    with zipfile.ZipFile(wheel) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            rel = info.filename
            top = rel.split("/")[0]
            if top.endswith(".data"):       # command-line extras; the helper uses none
                continue
            target = safe_target(site, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
            n += 1
            base = rel.rsplit("/", 1)[-1]
            if top.endswith(".dist-info") and base.upper().startswith(("LICENSE", "LICENCE", "NOTICE", "COPYING")):
                out_dir = licenses / name
                out_dir.mkdir(parents=True, exist_ok=True)
                inner = [p for p in rel.split("/")[1:-1] if p not in ("licenses", "license_files")]
                shutil.copyfile(target, out_dir / "-".join(inner + [base]))
                found += 1
            if top.endswith(".dist-info") and rel.count("/") == 1 and base == "METADATA":
                said = [line.split(":", 1)[1].strip() for line in target.read_text(encoding="utf-8").splitlines()
                        if line.startswith("License-Expression:")]
                if said and said[0] != licence:
                    raise BundleError(f"{name}: the library says its licence is {said[0]!r}; "
                                      f"helper_packages.json says {licence!r}. Check it and docs/CREDITS.md.")
    if not found:
        raise BundleError(f"{name}: no licence file was found inside {wheel.name}, so its licence could not ship.")
    return n


def compile_ahead(helper: Path) -> str:
    """Compile every .py with the bundled Python, so a game installed where players cannot
    write (Program Files) does not recompile on every start. Needs Windows to run it."""
    exe = helper / "python" / "python.exe"
    if os.name != "nt":
        return "not done (this step needs Windows; the helper still runs, a little slower to start)"
    r = subprocess.run([str(exe), "-m", "compileall", "-q", "--invalidation-mode", "unchecked-hash", str(helper)],
                       capture_output=True, text=True, timeout=900)
    # Python's own library holds a few files that are meant not to compile; only our code must.
    r2 = subprocess.run([str(exe), "-m", "compileall", "-q", "--invalidation-mode", "unchecked-hash",
                         str(helper / "app")], capture_output=True, text=True, timeout=300)
    if r2.returncode != 0:
        raise BundleError("The helper's own code did not compile:\n" + r2.stdout + r2.stderr)
    return "done" if r.returncode == 0 else "done (some library files were skipped)"


NOTICES = REPO / "docs" / "release" / "THIRD_PARTY_NOTICES.txt"
FONTS = REPO / "art" / "fonts"


def check_notices() -> list:
    """The papers that must travel with the game itself, not with the helper: the notices
    (every asset's author and licence) and the licence text of each typeface. Checked before
    anything is unpacked, so a typeface without its licence text leaves no half-made folder."""
    if not NOTICES.is_file():
        raise BundleError(f"{NOTICES} is missing. Run: python -m tools.release.credits")
    faces = sorted({f.name.split("-")[0] for f in FONTS.glob("*.ttf")})
    texts = sorted(FONTS.glob("*.txt"))
    if not faces:
        raise BundleError(f"No typefaces found in {FONTS}.")
    for face in faces:
        if not any(t.name.split("-")[0] == face for t in texts):
            raise BundleError(f"The typeface {face} in {FONTS} has no licence text beside it.")
    return texts


def copy_notices(out: Path, texts: list) -> list:
    made = ["THIRD_PARTY_NOTICES.txt"]
    shutil.copyfile(NOTICES, out / "THIRD_PARTY_NOTICES.txt")
    dest = out / "Licenses" / "Fonts"
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("*.txt"):          # only licence texts live here; a renamed one must not linger
        old.unlink()
    for t in texts:
        shutil.copyfile(t, dest / t.name)
        made.append(f"Licenses/Fonts/{t.name}")
    return made


def folder_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def bundle(out: Path, cache: Path, python_archive: Path | None = None, with_sdk: bool = True,
           offline: bool = False, compile_pyc: bool = True) -> dict:
    out = out.resolve()
    texts = check_notices()
    out.mkdir(parents=True, exist_ok=True)
    helper = out / "Helper"
    if helper.exists():
        # Only ever remove a folder this script made (the marker is written first, so a run
        # that failed half-way can simply be run again).
        if not (helper / MARKER).is_file() and not (helper / "manifest.json").is_file() and any(helper.iterdir()):
            raise BundleError(f"{helper} exists and was not made by this script. Move it away first.")
        shutil.rmtree(helper)
    licenses = helper / "licenses"
    licenses.mkdir(parents=True)
    (helper / MARKER).write_text("Made by tools/release/bundle_helper.py\n", encoding="ascii")

    if python_archive:
        archive, pinned = Path(python_archive), False
        if not archive.is_file():
            raise BundleError(f"No such file: {archive}")
    else:
        archive, pinned = fetch(PYTHON_URL, PYTHON_SHA256, cache, f"python.{PYTHON_VERSION}.nupkg", offline), True
    py = unpack_python(archive, helper / "python")
    shutil.copyfile(helper / "python" / "LICENSE.txt", licenses / "Python-LICENSE.txt")

    app_files = copy_app(helper / "app")

    packages = []
    if with_sdk:
        (helper / "site").mkdir()
        for p in load_packages()["packages"]:
            wheel = fetch(p["url"], p["sha256"], cache, p["file"], offline)
            unpack_wheel(wheel, helper / "site", licenses, p["name"], p["license"])
            packages.append({k: p[k] for k in ("name", "version", "license", "sha256")})

    (helper / "README.txt").write_text(README, encoding="ascii", newline="\r\n")
    (out / "Play Nocturne.cmd").write_bytes(CMD.encode("ascii"))
    (out / "Report a problem.cmd").write_bytes(REPORT_CMD.encode("ascii"))
    notices = copy_notices(out, texts)

    compiled = compile_ahead(helper) if compile_pyc else "not done (switched off)"
    manifest = {
        "python": {"version": PYTHON_VERSION if pinned else "from --python-archive",
                   "sha256": sha256(archive), "pinned": pinned, **py},
        "app_files": app_files,
        "claude_sdk": bool(with_sdk),
        "packages": packages,
        "notices": notices,
        "compiled_ahead": compiled,
        "size_mb": round(folder_size(helper) / 1e6, 1),
        "game_found": (out / "Nocturne.exe").is_file(),
    }
    (helper / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Put the conversation helper and its Python beside the packaged game.")
    ap.add_argument("--out", required=True, help="the folder that holds Nocturne.exe")
    ap.add_argument("--cache", default=str(REPO / "builds" / ".helper-cache"), help="where downloads are kept")
    ap.add_argument("--python-archive", help="use this Python archive instead of the pinned download (tests)")
    ap.add_argument("--no-claude-sdk", action="store_true", help="leave Anthropic's SDK out (Claude then cannot be chosen)")
    ap.add_argument("--offline", action="store_true", help="never download; fail if the cache lacks a file")
    ap.add_argument("--no-compile", action="store_true", help="skip compiling ahead")
    args = ap.parse_args(argv)
    try:
        m = bundle(Path(args.out), Path(args.cache), args.python_archive, not args.no_claude_sdk,
                   args.offline, not args.no_compile)
    except Exception as e:      # one plain line for the nightly report, whatever went wrong
        print(f"FAIL: {e}" if isinstance(e, BundleError) else f"FAIL: {type(e).__name__}: {e}")
        return 1
    print(f"Helper bundled: {m['size_mb']} MB, Python {m['python']['version']}, "
          f"{len(m['packages'])} SDK packages, compiled ahead: {m['compiled_ahead']}, "
          f"notices and {len(m['notices']) - 1} font licences beside the game.")
    if not m["game_found"]:
        print("Note: there is no Nocturne.exe in that folder yet; Play Nocturne.cmd needs it beside it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
