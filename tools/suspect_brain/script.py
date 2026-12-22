"""A scripted night, for testing the packaged game, which nobody can click from outside.

Started with -NocturneCase, the game asks POST /bp/script every second and a half, says what it sees,
and is handed one thing to do (tools/unreal/perf/bp_detective_case.dsl carries each out through the
same objects a player's clicks reach). The steps come from a file named in NOCTURNE_CASE_SCRIPT, made
by tests/make_case_script.py from the play-through bot's route. A released game has no such file and
the door answers "off" there whatever the surroundings say (server.RELEASED).

One step a line, tab between fields:   verb  a  b  c  expect  until  patience
  expect    notebook lines that must be there before the next step is handed out (comma between)
  until     what the game must report first (comma between): key=value, key (anything), !key (nothing)
  patience  how many askings to wait for both (default 20); then the step is logged FAIL and the run goes on
The record (case_run.tsv beside the save) has a SENT row as a step goes out and an OK or FAIL row once
it is settled.
"""
import os
import threading
import time
from pathlib import Path

from . import bridge

ENV = "NOCTURNE_CASE_SCRIPT"
FIELDS = 7


def saw_dict(saw: str) -> dict:
    out = {}
    for part in (saw or "").split("|"):
        key, _, value = part.partition("=")
        if key.strip():
            out[key.strip()] = value.strip()
    return out


class CaseScript:
    def __init__(self, path, record):
        rows = [l.rstrip("\r\n") for l in Path(path).read_text(encoding="utf-8").split("\n")]
        self.steps = [(r.split("\t") + [""] * FIELDS)[:FIELDS] for r in rows if r.strip() and not r.startswith("#")]
        self.record = Path(record)
        self.at, self.waited, self.pending = 0, 0, None
        self.lock = threading.Lock()

    def _write(self, mark: str, n: int, step, saw: str, notebook) -> None:
        try:
            self.record.parent.mkdir(parents=True, exist_ok=True)
            with self.record.open("a", encoding="utf-8") as f:
                f.write("\t".join([time.strftime("%H:%M:%S"), mark, str(n), step[0], step[1], step[2][:60],
                                   saw.replace("\t", " "), ",".join(sorted(notebook))]) + "\n")
        except OSError:
            pass                                # a record that cannot be written must not stop the run

    @staticmethod
    def met(step, saw: str, notebook) -> bool:
        seen = saw_dict(saw)
        for item in filter(None, step[4].split(",")):
            if item not in notebook:
                return False
        for want in filter(None, step[5].split(",")):
            if want.startswith("!"):
                if seen.get(want[1:], ""):
                    return False
            elif "=" in want:
                key, _, value = want.partition("=")
                if seen.get(key, "") != value:
                    return False
            elif not seen.get(want, ""):
                return False
        return True

    def next(self, saw: str, notebook) -> str:
        with self.lock:
            if self.pending is not None:
                step = self.pending
                ok = self.met(step, saw, notebook)
                patience = int(step[6]) if step[6].isdigit() else 20
                if not ok and self.waited < patience:
                    self.waited += 1
                    # A live model may not say a line it was only cued to volunteer; the engine says the written
                    # line once the cue has gone unsaid three times (engine.VOLUNTEER_AFTER). So a question whose
                    # note has not come is put again, as a player would put it, at each quarter of its patience.
                    if step[0] == "ask" and patience >= 40 and self.waited % (patience // 4) == 0 and self.waited < patience:
                        self._write("AGAIN", self.at, step, saw, notebook)
                        return bridge.line("script", step[0], step[1], step[2], step[3])
                    return bridge.line("script", "wait", "", "", "")
                self._write("OK" if ok else "FAIL", self.at, step, saw, notebook)
                self.pending, self.waited = None, 0
            if self.at >= len(self.steps):
                return bridge.line("script", "off", "", "", "")
            step = self.steps[self.at]
            self.at += 1
            self.pending = step
            self._write("SENT", self.at, step, saw, notebook)
            return bridge.line("script", step[0], step[1], step[2], step[3])


def from_surroundings(record) -> "CaseScript | None":
    path = os.environ.get(ENV, "")
    if not path or not Path(path).is_file():
        return None
    try:
        return CaseScript(path, record)
    except (OSError, UnicodeError):
        return None
