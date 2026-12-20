"""Starts Nocturne with its conversation helper, and stops the helper when the game closes.

In a released build this file is `Helper\\app\\launch.py`, run by the Python that ships in
`Helper\\python` (decision D20, docs/release/HELPER_BUNDLE.md). The player double-clicks
`Play Nocturne.cmd`; a store's launcher runs the same line. Nothing is installed and the
player's PC needs no Python of its own.

What it does, in order:
  1. Opens the helper (tools/suspect_brain/server.py's handler) on this PC only. It asks for
     port 8765, and takes any free port if another program holds that one.
  2. Starts Nocturne.exe from the folder above `Helper`, adding `-NocturneHelperPort=<port>`
     to the command line so the game knows where to call. Anything else on the command line
     is handed to the game untouched.
  3. Waits until the game has closed, then closes the helper and ends with the game's result.

It has no window, so everything it would print goes to
%LOCALAPPDATA%\\Nocturne\\helper.log (the last run is kept as helper.previous.log).
No key is ever written there: the helper logs addresses, never what was sent.

For tests and for trying it by hand:
    python launch.py --game <program> [--game-arg X ...] [--provider mock] [--port N] [--log FILE]
"""
import argparse
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

DEFAULT_PORT = 8765
PORT_SWITCH = "-NocturneHelperPort="
HERE = Path(__file__).resolve().parent


class _Server(ThreadingHTTPServer):
    # On Windows the usual "reuse address" setting lets two programs open the same port, and
    # one of them then never hears a call. Off, so a port in use is refused and we move on.
    allow_reuse_address = (os.name != "nt")
    daemon_threads = True

    def server_bind(self):
        if os.name == "nt":         # and no later program may open our port beside us
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def log_path(explicit=None) -> Path:
    if explicit:
        return Path(explicit)
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    root = Path(base) if base else Path.home() / ".nocturne"
    return root / "Nocturne" / "helper.log"


def open_log(path: Path):
    """Send everything printed to a file. Under pythonw there is no screen to print to, and
    the helper's request log would otherwise fail on every call."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if path.exists():
                os.replace(path, path.with_name("helper.previous.log"))
        except OSError:             # a second game is running and holds the log: write beside it
            path = path.with_name(f"helper.{os.getpid()}.log")
        f = open(path, "w", encoding="utf-8", buffering=1)
    except OSError:
        f = open(os.devnull, "w", encoding="utf-8")
    sys.stdout = sys.stderr = f
    return f


def say(msg: str):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def tell_player(text: str):
    """A plain Windows message box: the launcher has no window of its own."""
    say("MESSAGE: " + text)
    if os.name == "nt" and not os.environ.get("NOCTURNE_NO_DIALOG"):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, "Nocturne", 0x10)
        except Exception as e:      # never let the message itself stop the game
            say(f"could not show the message: {e!r}")


def find_game(explicit=None):
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    root = HERE.parent.parent                      # <game folder>\Helper\app\launch.py
    p = root / "Nocturne.exe"
    return p if p.is_file() else None


def start_helper(provider: str, port: int):
    """Returns (server, port), or (None, reason) if the helper could not start."""
    try:
        from tools.suspect_brain import server
        from tools.suspect_brain.providers import make
        server.PROVIDER = make(provider)
        server.start_saving()                      # the night is kept as the player goes (tools/suspect_brain/saves.py)
        server.warm_up()        # the free AI on this PC takes minutes to load the first time: start now
    except Exception as e:
        return None, f"the conversation logic did not load: {e!r}"

    class Handler(server.Handler):
        # /give hands the player any clue. It exists for tests and never answers in a released game,
        # whatever the helper's own switches say.
        def do_POST(self):
            if self.path.split("?", 1)[0].rstrip("/") == "/give":
                return self._json({"error": "not found"}, 404)
            return super().do_POST()

    last = None
    for candidate in ([port] if port else []) + [0]:
        try:
            httpd = _Server(("127.0.0.1", candidate), Handler)
        except OSError as e:
            last = e
            say(f"port {candidate} is not free ({e}); trying another")
            continue
        threading.Thread(target=httpd.serve_forever, name="helper", daemon=True).start()
        return httpd, httpd.server_address[1]
    return None, f"no port could be opened: {last!r}"


def game_programs(game: Path):
    """The names of the game's own programs. Unreal's Nocturne.exe is a small starter that runs
    the real program from <Project>\\Binaries\\Win64; that one is what must have closed."""
    names = {game.name.lower()}
    for exe in game.parent.glob("*/Binaries/Win64/*.exe"):
        if not exe.name.lower().startswith("crashreportclient"):
            names.add(exe.name.lower())
    return names


def still_running(names) -> bool:
    if os.name != "nt":
        return False
    try:
        tasklist = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tasklist.exe")
        out = subprocess.run([tasklist, "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=20,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.lower()
    except Exception as e:
        say(f"could not list running programs: {e!r}")
        return False
    return any(f'"{n}"' in out for n in names)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # The log opens first: with no window, it is the only place a mistake on the command line can show.
    log = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--log"), None)
    open_log(log_path(log))
    # REMOVE BEFORE RELEASE: the frame record (tools/suspect_brain/frames.py) is on by default while the stutter
    # Jacob saw is being measured, so every play writes %APPDATA%\\Nocturne\\frames.csv. NOCTURNE_FRAME_LOG=0 turns it off.
    os.environ.setdefault("NOCTURNE_FRAME_LOG", "1")
    say(f"launcher: Python {sys.version.split()[0]} at {sys.executable}")
    say("looks for code in: " + " | ".join(sys.path))
    # No -h: every switch the launcher does not know belongs to the game.
    ap = argparse.ArgumentParser(description="Start Nocturne with its conversation helper.", allow_abbrev=False,
                                 add_help=False)
    ap.add_argument("--game", help="the program to start (default: Nocturne.exe in the folder above Helper)")
    ap.add_argument("--game-arg", action="append", default=[], help="tests: put this before the game's other arguments")
    ap.add_argument("--provider", default="player", help="player (the key from Settings, the default) or mock")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--log", help="where to write the log")
    args, for_game = ap.parse_known_args(argv)

    game = find_game(args.game)
    if not game:
        tell_player("Nocturne.exe was not found. Keep the Helper folder and Play Nocturne.cmd "
                    "in the same folder as Nocturne.exe.")
        return 2

    httpd, port = start_helper(args.provider, args.port)
    cmd = [str(game)] + args.game_arg + for_game
    if httpd:
        say(f"helper listening on http://127.0.0.1:{port}")
        cmd.append(f"{PORT_SWITCH}{port}")
    else:
        # The game still starts; its own screens say that the suspects cannot answer.
        say(f"HELPER NOT RUNNING: {port}")

    say("starting " + " ".join(cmd))
    try:
        proc = subprocess.Popen(cmd, cwd=str(game.parent))
    except OSError as e:
        tell_player(f"Nocturne could not be started: {e}")
        return 2
    code = proc.wait()
    names = game_programs(game) if not args.game else set()
    while names and still_running(names):
        time.sleep(2)
    say(f"the game closed (result {code}); closing the helper")
    if httpd:
        httpd.shutdown()
        httpd.server_close()
    return code


if __name__ == "__main__":
    sys.exit(main())
