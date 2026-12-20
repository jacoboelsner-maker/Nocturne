"""Gathers what the team needs to look at a crash or a fault, into one zip on the player's Desktop.

In a released build this file is `Helper\\app\\report.py`, run by the Python that ships in
`Helper\\python` when the player double-clicks `Report a problem.cmd` beside Nocturne.exe
(docs/release/BUG_REPORTS.md). Standard library only.

NOTHING IS SENT ANYWHERE. The tool makes a file and shows the player where it is; the player
looks inside if they wish and sends it themselves.

What goes in (each only if it exists):
    logs/          the game's newest logs (%LOCALAPPDATA%\\Nocturne\\Saved\\Logs), the last 2 MB of each
    helper/        helper.log and the run before it (%LOCALAPPDATA%\\Nocturne)
    crashes/       the two newest crash folders (%LOCALAPPDATA%\\Nocturne\\Saved\\Crashes)
    settings/      settings.json and ai_settings.json (%APPDATA%\\Nocturne): choices only, never a key
    build/         the build's version file and the Helper's manifest, from the game's folder
    system.txt     Windows version, processor, memory, graphics card and driver
    what_happened.txt   the player's own sentence, if they typed one
    README.txt     in plain words, exactly what is inside and what was left out

What is taken out before anything is written, from text and from crash dumps alike:
    AI keys        anything shaped like a key of Anthropic, OpenAI, xAI or Google, and whatever
                   follows "Bearer", "x-api-key", "api_key" or "key="
    the Windows user name, alone and in paths (C:\\Users\\<user>)
    the computer's name

It never reads Windows Credential Manager, where the key is kept (tools/suspect_brain/keystore.py),
and it imports nothing from the helper, so it cannot.

    python report.py                       ask one question, write the zip, open its folder
    python report.py --note "..." --quiet  no question, no folder opened
    python report.py --local DIR --roaming DIR --game-dir DIR --out DIR --user NAME --computer NAME   (tests)
"""
from __future__ import annotations

import argparse
import io
import os
import platform
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

MAX_TEXT = 2_000_000            # of one log, the last this many bytes are kept
MAX_DUMP = 15_000_000           # a crash dump larger than this is left out
MAX_TOTAL = 20_000_000          # of everything together, before it is zipped
GAME_LOGS = 3
HELPER_LOGS = 3
CRASH_FOLDERS = 2
CRASH_FILES = 60                # of one crash folder; Unreal writes about five

REMOVED = "<removed>"
USER = "<user>"
COMPUTER = "<computer>"

TEXT_ENDINGS = (".log", ".txt", ".xml", ".runtime-xml", ".json", ".ini", ".csv", ".wer")
DUMP_ENDINGS = (".dmp",)        # anything else in a crash folder is left out: a packed file cannot be searched
KEY_CHARS = r"A-Za-z0-9_\-"
# The shapes of the keys the game accepts (docs/AI_KEY_SETUP.md), longest prefix first.
KEY_SHAPES = [
    r"sk-ant-[%s]{8,}" % KEY_CHARS,         # Anthropic
    r"sk-[%s]{16,}" % KEY_CHARS,            # OpenAI
    r"xai-[%s]{16,}" % KEY_CHARS,           # xAI
    r"AIza[%s]{20,}" % KEY_CHARS,           # Google
    r"AQ\.[%s]{20,}" % KEY_CHARS,           # Google's newer key shape
]
KEY_RE = re.compile("|".join(KEY_SHAPES))
BEARER_RE = re.compile(r"(?i)(bearer\s+)([^\s\"'<>,;]+)")
NAMED_RE = re.compile(r"(?i)((?:x-api-key|x-goog-api-key|api[_-]?key|apikey)[\"']?\s*[:=]\s*[\"']?)([^\s\"'&,;<>]+)")
QUERY_RE = re.compile(r"(?i)([?&]key=)([^\s&\"'<>]+)")
# A user's folder name may hold spaces ("John Smith"), so it runs to the next slash or the end of the line.
# In a sentence that takes a few words too many, which is the safe side to err on.
USERS_RE = re.compile(r"(?i)([A-Za-z]:[\\/]+Users[\\/]+)([^\\/\"'<>|:*?\r\n]{1,64})")
HOME_RE = re.compile(r"(/home/|/Users/)([^/\s\"'<>]+)")
SHARED_FOLDERS = {"public", "default", "all users", "default user", USER}

# The same shapes for raw bytes (a crash dump). Values are cut to the letters a key or a token can hold.
_TOK = rb"[A-Za-z0-9_\-.~+/=]+"
RAW_RES = [re.compile(shape.encode()) for shape in KEY_SHAPES]
RAW_VALUE_RES = [
    re.compile(rb"(?i)(bearer[ \t]+)(" + _TOK + rb")"),
    re.compile(rb"(?i)((?:x-api-key|x-goog-api-key|api[_-]?key|apikey)[\"']?[ \t]*[:=][ \t]*[\"']?)(" + _TOK + rb")"),
    re.compile(rb"(?i)([?&]key=)(" + _TOK + rb")"),
    re.compile(rb"(?i)([A-Za-z]:[\\/]+Users[\\/]+)([^\\/\"'<>|:*?\x00\xff\r\n]{1,64})"),
]
_NOT_ZERO = bytes([0]) + bytes([0xFF]) * 255
_RAW_SHARED = {b"public", b"default", b"all users", b"default user"}


def _name_re(name: str):
    """A short name only as a whole word: the user "Tim" must not blank "Runtime" or VCRUNTIME140.dll.
    A name of six letters or more goes wherever it stands (giulietta92@..., GiuliettaPC)."""
    return r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])" if len(name) < 6 else re.escape(name)


class Redactor:
    """Takes keys, the user's name and the computer's name out of text and out of raw bytes."""

    def __init__(self, user: str = "", computer: str = ""):
        self.names = []
        for name, word in ((user, USER), (computer, COMPUTER)):
            name = (name or "").strip()
            if len(name) >= 3:              # a one- or two-letter name would blank half of every log;
                self.names.append((name, word))     # in a path it is still caught by the Users\ rule
        self.count = 0

    def _sub(self, rx, repl, s):
        s, n = rx.subn(repl, s)
        self.count += n
        return s

    def text(self, s: str) -> str:
        s = self._sub(KEY_RE, REMOVED, s)
        s = self._sub(BEARER_RE, lambda m: m.group(1) + REMOVED, s)
        s = self._sub(NAMED_RE, lambda m: m.group(1) + REMOVED, s)
        s = self._sub(QUERY_RE, lambda m: m.group(1) + REMOVED, s)

        def folder(m):
            return m.group(0) if m.group(2).strip().lower() in SHARED_FOLDERS else m.group(1) + USER
        s = self._sub(USERS_RE, folder, s)
        s = self._sub(HOME_RE, folder, s)
        for name, word in self.names:
            s = self._sub(re.compile(_name_re(name), re.I), word, s)
        return s

    def _spans(self, data: bytes) -> list:
        """Where, in one-byte text, something must go: (start, end) pairs."""
        spans = [m.span() for rx in RAW_RES for m in rx.finditer(data)]
        for rx in RAW_VALUE_RES:
            spans += [m.span(2) for m in rx.finditer(data) if m.group(2).strip().lower() not in _RAW_SHARED]
        for name, _ in self.names:
            spans += [m.span() for m in re.finditer(_name_re(name).encode("utf-8", "replace"), data, re.I)]
        return spans

    def raw(self, data: bytes) -> bytes:
        """For a crash dump: every match is overwritten with the same number of 'x', so the file keeps its
        size and its layout and a debugger still opens it. Windows keeps much of its text two bytes a letter,
        so the same search runs three times: over the bytes as they are, and over every second byte from an
        even and from an odd start, where a match counts only if the bytes between its letters are all zero."""
        out = bytearray(data)
        for a, b in self._spans(data):
            out[a:b] = b"x" * (b - a)
            self.count += 1
        for start in (0, 1):
            letters, between = data[start::2], data[start + 1::2]
            if not letters:
                continue
            # A letter whose other byte is not zero is no letter of two-byte text: it becomes 0xFF, which
            # no pattern matches, so a match can neither run through it nor lean on it as a neighbour.
            mask = between.translate(_NOT_ZERO).ljust(len(letters), b"\xff")
            n = len(letters)
            letters = (int.from_bytes(letters, "big") | int.from_bytes(mask, "big")).to_bytes(n, "big")
            for a, b in self._spans(letters):
                for i in range(a, b):
                    out[start + 2 * i] = 0x78
                self.count += 1
        # A name with a letter outside plain ASCII ("José") is not found by the passes above in two-byte text.
        for name, _ in self.names:
            if not name.isascii():
                for form in {name, name.lower(), name.upper(), name.title()}:
                    wide = form.encode("utf-16-le")
                    at = data.find(wide)
                    while at >= 0:
                        out[at:at + len(wide)] = b"x\x00" * (len(wide) // 2)
                        self.count += 1
                        at = data.find(wide, at + len(wide))
        return bytes(out)


def decode(data: bytes, cut: bool = False) -> str:
    """Bytes of a log as text. Windows writes some logs two bytes a letter, with or without a mark at the
    start, and a file that was cut (`cut`) has lost its mark and may begin in the middle of a letter or a key:
    the alignment is found by where the zero bytes are, and the first, partial line is dropped."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff") and not cut:
        text = data.decode("utf-16", "replace")
    elif data[:3] == b"\xef\xbb\xbf" and not cut:
        text = data[3:].decode("utf-8", "replace")
    else:
        probe = data[:4096]
        even, odd = probe[0::2].count(0), probe[1::2].count(0)
        if len(probe) >= 8 and max(even, odd) > len(probe) // 4:       # every other byte is mostly zero
            if odd >= even:
                text = data[:len(data) // 2 * 2].decode("utf-16-le", "replace")
            elif cut:                                                   # little-endian, cut in mid-letter
                text = data[1:1 + (len(data) - 1) // 2 * 2].decode("utf-16-le", "replace")
            else:
                text = data[:len(data) // 2 * 2].decode("utf-16-be", "replace")
        else:
            text = data.decode("utf-8", "replace")
    if "\x00" in text:          # two-byte text that the test above did not recognise: the zero bytes between
        text = text.replace("\x00", "")     # the letters would hide a key from every pattern
    if cut:
        text = text.partition("\n")[2]
    return text


def is_link(path: Path) -> bool:
    """A link or a Windows junction: never followed, so the report cannot be led out of the game's folders."""
    try:
        junction = getattr(path, "is_junction", None)       # Python 3.12 and later
        return path.is_symlink() or bool(junction and junction())
    except OSError:
        return True


def walk(folder: Path, limit: int) -> tuple[list, bool]:
    """The files under a crash folder, links and junctions not entered, at most `limit` of them."""
    found, more = [], False
    for here, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not is_link(Path(here) / d))
        for n in sorted(names):
            f = Path(here) / n
            if is_link(f) or not f.is_file():
                continue
            if len(found) >= limit:
                return found, True
            found.append(f)
    return found, more


def read_tail(path: Path, limit: int) -> tuple[bytes, bool]:
    size = path.stat().st_size
    with open(path, "rb") as f:
        if size > limit:
            f.seek(size - limit)
            return f.read(), True
        return f.read(), False


def newest(paths, n: int) -> list:
    def when(p):
        try:
            return p.stat().st_mtime
        except OSError:
            return 0
    return sorted(paths, key=when, reverse=True)[:n]


def listing(folder: Path, pattern: str = "*") -> list:
    try:
        return [p for p in folder.glob(pattern)]
    except OSError:
        return []


def system_summary() -> str:
    """Windows version, processor, memory and graphics card. Every part may fail without stopping the rest."""
    lines = []

    def add(label, fn):
        try:
            v = fn()
            if v:
                lines.append(f"{label}: {v}")
        except Exception as e:      # this is a report about a fault: it must not fail itself
            lines.append(f"{label}: could not be read ({type(e).__name__})")

    add("System", platform.platform)
    add("Processor", lambda: platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", ""))
    add("Processor threads", os.cpu_count)

    def memory():
        if os.name != "nt":
            return ""
        import ctypes

        class Mem(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + \
                       [(n, ctypes.c_ulonglong) for n in ("total", "avail", "a", "b", "c", "d", "e")]
        m = Mem()
        m.dwLength = ctypes.sizeof(Mem)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return f"{m.total / 2**30:.1f} GB, {m.avail / 2**30:.1f} GB free"
    add("Memory", memory)

    def graphics():
        if os.name != "nt":
            return ""
        ps = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        ask = ("Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + ', driver ' + $_.DriverVersion + "
               "' (' + $_.DriverDate.ToString('yyyy-MM-dd') + '), ' + $_.CurrentHorizontalResolution + ' x ' + $_.CurrentVerticalResolution }")
        out = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", ask], capture_output=True, text=True,
                             timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return "; ".join(x.strip() for x in out.splitlines() if x.strip())
    add("Graphics", graphics)
    return "\n".join(lines) + "\n"


def default_desktop() -> Path:
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    for p in (home / "Desktop", Path(os.environ.get("OneDrive", home / "OneDrive")) / "Desktop"):
        if p.is_dir():
            return p
    return home


def make_report(local: Path | None = None, roaming: Path | None = None, game_dir: Path | None = None,
                out_dir: Path | None = None, user: str | None = None, computer: str | None = None,
                note: str = "", system=system_summary, now: float | None = None,
                max_total: int = MAX_TOTAL, max_dump: int = MAX_DUMP, max_text: int = MAX_TEXT) -> dict:
    """Writes the zip. Returns {"zip": path, "files": [names], "left_out": [(name, why)], "removed": count}."""
    env = os.environ
    local = Path(local) if local else Path(env.get("LOCALAPPDATA") or Path.home() / ".nocturne")
    roaming = Path(roaming) if roaming else Path(env.get("APPDATA") or Path.home() / ".config")
    game_dir = Path(game_dir) if game_dir else HERE.parent.parent       # <game folder>\Helper\app\report.py
    out_dir = Path(out_dir) if out_dir else default_desktop()
    user = env.get("USERNAME") or env.get("USER") or "" if user is None else user
    computer = env.get("COMPUTERNAME") or platform.node() if computer is None else computer
    red = Redactor(user, computer)
    profile = Path(env.get("USERPROFILE") or "").name       # the folder's name can differ from the account's
    if len(profile) >= 3 and profile.lower() not in SHARED_FOLDERS and profile.lower() != (user or "").lower():
        red.names.append((profile, USER))

    files: list[tuple[str, bytes]] = []
    left_out: list[tuple[str, str]] = []
    used = 0

    def add(name: str, data: bytes):
        nonlocal used
        if used + len(data) > max_total:
            left_out.append((name, "the report was already at its size limit"))
            return
        used += len(data)
        files.append((name, data))

    def add_text(name: str, path: Path):
        if is_link(path):
            left_out.append((name, "a link, not a file"))
            return
        if used >= max_total:
            left_out.append((name, "the report was already at its size limit"))
            return
        try:
            data, cut = read_tail(path, max_text)
        except OSError as e:
            left_out.append((name, f"could not be read ({type(e).__name__})"))
            return
        text = red.text(decode(data, cut))
        if cut:
            text = f"[Only the last {max_text // 1000} KB of this file are here.]\n" + text
        add(name, text.encode("utf-8"))

    def add_file(name: str, path: Path):
        if path.name.lower().endswith(TEXT_ENDINGS):
            return add_text(name, path)
        if not path.name.lower().endswith(DUMP_ENDINGS):
            left_out.append((name, "not a kind of file this tool can search for keys and names"))
            return
        try:
            size = path.stat().st_size
            if is_link(path):
                left_out.append((name, "a link, not a file"))
                return
            if used + size > max_total:
                left_out.append((name, "the report was already at its size limit"))
                return
            if size > max_dump:
                left_out.append((name, f"too large ({size // 1_000_000} MB)"))
                return
            add(name, red.raw(path.read_bytes()))
        except OSError as e:
            left_out.append((name, f"could not be read ({type(e).__name__})"))

    # A Development build keeps its Saved folder beside the game; a Shipping build under %LOCALAPPDATA%.
    saved = [local / "Nocturne" / "Saved", game_dir / "Nocturne" / "Saved"]

    for p in newest([f for s in saved for f in listing(s / "Logs", "*.log")], GAME_LOGS):
        add_text("logs/" + red.text(p.name), p)
    for p in newest(listing(local / "Nocturne", "helper*.log"), HELPER_LOGS):
        add_text("helper/" + red.text(p.name), p)
    for p in (roaming / "Nocturne" / "settings.json", roaming / "Nocturne" / "ai_settings.json"):
        if p.is_file():
            add_text("settings/" + p.name, p)
    for p in (game_dir / "build.txt", game_dir / "version.txt", game_dir / "Helper" / "manifest.json"):
        if p.is_file():
            add_text("build/" + p.name, p)

    crash_dirs = newest([d for s in saved for d in listing(s / "Crashes") if d.is_dir() and not is_link(d)], CRASH_FOLDERS)
    for d in crash_dirs:
        found, more = walk(d, CRASH_FILES)
        if more:
            left_out.append(("crashes/" + red.text(d.name), f"more than {CRASH_FILES} files; the rest were left out"))
        # The small text files first, so a large dump can never push them out.
        inside = sorted(found, key=lambda f: (not f.name.lower().endswith(TEXT_ENDINGS), f.name.lower()))
        for f in inside:
            rel = "/".join(red.text(part) for part in f.relative_to(d.parent).parts)
            add_file("crashes/" + rel, f)

    try:
        add("system.txt", red.text(system()).encode("utf-8"))
    except Exception as e:
        left_out.append(("system.txt", f"could not be read ({type(e).__name__})"))
    if note.strip():
        add("what_happened.txt", red.text(note.strip()[:4000] + "\n").encode("utf-8"))

    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
    readme = [
        "Nocturne problem report, made " + time.strftime("%Y-%m-%d %H:%M", time.localtime(now)),
        "",
        "This file was made on your PC by \"Report a problem.cmd\". It has not been sent to anyone.",
        "Look inside if you like, then send it the way the game's store page says.",
        "",
        "Taken out before anything was written: AI keys, your Windows user name and your PC's name",
        f"({red.count} place(s) changed). Your AI key is kept by Windows and was never read.",
        "The conversation helper's notes do not hold what you typed to the suspects or what they",
        "answered. The game's own log (the logs folder) is Unreal Engine's: look through it if you",
        "want to be sure of what it holds before you send this.",
        "",
        "Inside:",
    ]
    readme += [f"  {name}  ({len(data):,} bytes)" for name, data in files] or ["  nothing was found: has the game been started on this PC?"]
    if not crash_dirs:
        readme += ["", "No crash folder was found. That is normal if the game did not crash."]
    if left_out:
        readme += ["", "Left out:"] + [f"  {name}: {why}" for name, why in left_out]
    readme += ["", "Folders: logs = the game's own notes; helper = the conversation helper's notes; crashes = what",
               "Unreal Engine saved when the game stopped; settings = your choices in the Settings screen;",
               "build = which build this is; system.txt = Windows, processor, memory, graphics card.", ""]
    files.append(("README.txt", "\r\n".join(readme).encode("utf-8")))

    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"Nocturne-report-{stamp}.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            z.writestr(name, data)
    path.write_bytes(buf.getvalue())
    return {"zip": path, "files": [n for n, _ in files], "left_out": left_out, "removed": red.count}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Gather Nocturne's logs and crash files into one zip. Nothing is sent.")
    ap.add_argument("--note", help="one sentence about what happened (otherwise the tool asks)")
    ap.add_argument("--quiet", action="store_true", help="ask nothing and do not open the folder")
    ap.add_argument("--local", help="instead of %%LOCALAPPDATA%%")
    ap.add_argument("--roaming", help="instead of %%APPDATA%%")
    ap.add_argument("--game-dir", help="the folder that holds Nocturne.exe")
    ap.add_argument("--out", help="where the zip goes (default: the Desktop)")
    ap.add_argument("--user", help="the user name to take out (default: the signed-in one)")
    ap.add_argument("--computer", help="the computer name to take out (default: this one's)")
    args = ap.parse_args(argv)

    print("Nocturne: report a problem")
    print("This gathers the game's logs and crash files into one zip file on your Desktop.")
    print("Nothing is sent. AI keys, your user name and your PC's name are taken out.\n")
    note = args.note or ""
    if not note and not args.quiet:
        try:
            note = input("In a sentence, what happened? (Enter to skip)\n> ")
        except (EOFError, KeyboardInterrupt, OSError):
            note = ""
    try:
        r = make_report(args.local, args.roaming, args.game_dir, args.out, args.user, args.computer, note)
    except Exception as e:
        print(f"\nThe report could not be made: {type(e).__name__}: {e}")
        return 1
    print(f"\nDone. {len(r['files'])} files, in:\n  {r['zip']}")
    for name, why in r["left_out"]:
        print(f"  left out: {name} ({why})")
    print("\nOpen it to see what is inside (README.txt lists everything), then send it")
    print("the way the game's store page says.")
    if os.name == "nt" and not args.quiet:
        try:
            subprocess.Popen(["explorer.exe", "/select,", str(r["zip"])])
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
