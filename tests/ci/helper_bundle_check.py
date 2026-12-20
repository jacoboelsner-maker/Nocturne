"""The real helper bundle, on Windows, the way a player's PC will meet it (decision D20).

    python tests/ci/helper_bundle_check.py [--out DIR]

Run by the "Helper bundle" job on GitHub (and it runs on the studio PC too). It:
  1. builds the bundle for real: the pinned Python archive and the pinned SDK files;
  2. starts the bundled Python with a bare environment (no Python on the path, and the
     PC-wide Python settings pointed at nonsense) and checks it loads code only from the
     bundle, can make secure connections, and can load Anthropic's SDK and the Claude route;
  3. runs the repository's own conversation tests on the bundled copy with the bundled Python;
  4. double-clicks, in effect, "Play Nocturne.cmd" beside a stand-in game laid out as Unreal
     lays one out (a starter that hands over to the real program), in a folder whose name
     has spaces, brackets and an accent: the stand-in must be handed the helper's port, get
     answers from it for as long as it runs, and the helper must be gone once it has closed.

What this cannot show: the real game calling the helper (the stand-in is a 30-line program),
and a PC with no Python anywhere on its disk (GitHub's machines have one; step 2 shows the
bundle does not look for it).
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from tools.release import bundle_helper as bh     # noqa: E402

FAKE_GAME_CS = r'''
using System; using System.IO; using System.Net; using System.Text; using System.Threading;
class P {
  static int Main(string[] a) {
    var sb = new StringBuilder();
    string port = null;
    foreach (var x in a) { sb.AppendLine("arg " + x); if (x.StartsWith("-NocturneHelperPort=")) port = x.Substring(x.IndexOf('=') + 1); }
    sb.AppendLine("port " + port);
    try {
      var wc = new WebClient(); wc.Proxy = null;
      sb.AppendLine("ai " + wc.DownloadString("http://127.0.0.1:" + port + "/ai").Length);
      wc.Headers[HttpRequestHeader.ContentType] = "application/json";
      sb.AppendLine("observe " + wc.UploadString("http://127.0.0.1:" + port + "/observe", "{\"game\":\"g1\",\"item\":\"C05\"}").Length);
      sb.AppendLine("ok");
    } catch (Exception e) { sb.AppendLine("error " + e); }
    Thread.Sleep(6000);     // longer than the launcher's look every 2 s: the helper must outlast the starter
    try { var wc2 = new WebClient(); wc2.Proxy = null; sb.AppendLine("later " + wc2.DownloadString("http://127.0.0.1:" + port + "/ai").Length); sb.AppendLine("still-there"); }
    catch (Exception e) { sb.AppendLine("gone-early " + e.Message); }
    File.WriteAllText(Environment.GetEnvironmentVariable("NOCTURNE_FAKE_OUT"), sb.ToString());
    Thread.Sleep(2000);
    return 0;
  }
}
'''

STARTER_CS = r'''
using System; using System.Diagnostics; using System.IO; using System.Reflection;
class S {
  static int Main(string[] a) {
    string dir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
    var q = new System.Text.StringBuilder();
    foreach (var x in a) q.Append("\"" + x + "\" ");
    var p = new ProcessStartInfo(Path.Combine(dir, "Nocturne", "Binaries", "Win64", "Nocturne-Win64-Shipping.exe"), q.ToString());
    p.UseShellExecute = false;
    Process.Start(p);
    return 0;
  }
}
'''

INSIDE = r'''
import json, ssl, sys
import anthropic
import tools.suspect_brain as brain
from tools.suspect_brain.providers.anthropic import AnthropicProvider
AnthropicProvider(api_key="not-a-real-key")          # builds the SDK's client; calls nothing
ctx = ssl.create_default_context()
print(json.dumps({"exe": sys.executable, "prefix": sys.prefix, "path": sys.path, "version": sys.version.split()[0],
                  "sdk": anthropic.__version__, "sdk_file": anthropic.__file__, "brain_file": brain.__file__,
                  "isolated": sys.flags.isolated, "no_site": sys.flags.no_site,
                  "certs": ctx.cert_store_stats().get("x509_ca", 0)}))
'''

UNIT = r'''
import sys, unittest
sys.path.append(sys.argv[1])
import tools.suspect_brain as brain
print("testing", brain.__file__)
loaded = unittest.defaultTestLoader.loadTestsFromNames(["tests.test_suspect_brain", "tests.test_case_loop", "tests.test_providers"])
# One test is left out: it compares docs/VOICES.md with the code, and the bundle has no docs folder.
LEFT_OUT = "test_page_matches_the_data"
def flat(s):
    for t in s:
        if isinstance(t, unittest.TestSuite): yield from flat(t)
        else: yield t
suite = unittest.TestSuite(t for t in flat(loaded) if t._testMethodName != LEFT_OUT)
res = unittest.TextTestRunner(verbosity=1).run(suite)
print("COUNT", res.testsRun, "skipped", len(res.skipped))
# No test may be skipped for want of something: that would mean the bundle lacks it (the SDK, say).
# One skip is expected on Windows and says nothing about the bundle: the owner-only file mode test.
lacking = [why for _, why in res.skipped if "owner-only file mode" not in why]
for why in lacking:
    print("SKIPPED", why)
sys.exit(0 if res.wasSuccessful() and res.testsRun >= 140 and not lacking else 1)
'''

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:1500]})
    print(("ok    " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)
    return ok


def inside(path, root: Path) -> bool:
    try:
        Path(path).resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def bare_env(scratch: Path) -> dict:
    win = os.environ.get("SystemRoot", r"C:\Windows")
    env = {"SystemRoot": win, "windir": win, "PATH": os.path.join(win, "System32"),
           "COMSPEC": os.path.join(win, "System32", "cmd.exe"), "SystemDrive": os.environ.get("SystemDrive", "C:"),
           "TEMP": str(scratch / "temp"), "TMP": str(scratch / "temp"),
           "APPDATA": str(scratch / "appdata"), "LOCALAPPDATA": str(scratch / "localappdata"),
           "USERPROFILE": str(scratch / "profile"),
           # A PC-wide Python setting must make no difference to the bundled copy.
           "PYTHONHOME": r"C:\no-such-python", "PYTHONPATH": r"C:\no-such-python\Lib",
           "NOCTURNE_NO_DIALOG": "1"}
    for k in ("TEMP", "APPDATA", "LOCALAPPDATA", "USERPROFILE"):
        Path(env[k]).mkdir(parents=True, exist_ok=True)
    return env


def port_open(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=5).close()
        return True
    except OSError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "reports" / "helper"))
    args = ap.parse_args()
    if os.name != "nt":
        print("This check needs Windows.")
        return 2
    report = Path(args.out)
    report.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="nocturne-helper-"))
    # A folder name of the awkward kind a player's PC has: spaces, brackets, an accent.
    game_dir = scratch / "Jeux (x86)" / "Noc turne \u00e9t\u00e9" / "Windows"
    helper = game_dir / "Helper"
    env = bare_env(scratch)

    # 1. Build it for real.
    try:
        m = bh.bundle(game_dir, REPO / "builds" / ".helper-cache")
        check("The bundle builds from the pinned downloads", True)
        print(f"      {m['size_mb']} MB; compiled ahead: {m['compiled_ahead']}")
        check("The code is compiled ahead", m["compiled_ahead"].startswith("done")
              and list((helper / "app").rglob("launch.cpython-*.pyc")), m["compiled_ahead"])
        shutil.copyfile(helper / "manifest.json", report / "manifest.json")
        lacking = [p["name"] for p in m["packages"] if not any((helper / "licenses" / p["name"]).glob("*"))]
        check("Every bundled library's licence text is in Helper\\licenses", m["packages"] and not lacking, lacking)
        absent = [n for n in m["notices"] if not (game_dir / n).is_file()]
        check("The notices and the typefaces' licence texts are beside the game",
              len(m["notices"]) > 1 and not absent, absent)
    except Exception as e:
        check("The bundle builds from the pinned downloads", False, repr(e))
        return finish(report)

    # 2. The bundled Python, alone.
    r = subprocess.run([str(helper / "python" / "python.exe"), "-c", INSIDE], env=env, cwd=str(scratch),
                       capture_output=True, text=True, timeout=180)
    if check("The bundled Python starts in a bare environment and loads the SDK", r.returncode == 0, r.stderr):
        info = json.loads(r.stdout.strip().splitlines()[-1])
        print("      " + json.dumps({k: info[k] for k in ("version", "sdk", "certs")}))
        check("It is the pinned Python", info["version"] == bh.PYTHON_VERSION, info["version"])
        check("It loads code only from the bundle",
              all(inside(p, helper) for p in info["path"]) and inside(info["exe"], helper)
              and inside(info["sdk_file"], helper / "site") and inside(info["brain_file"], helper / "app"),
              info["path"])
        check("It ignores the PC's Python settings", info["isolated"] == 1 and info["no_site"] == 1, info)
        check("It can check a secure connection (Windows certificates found)", info["certs"] > 0, info["certs"])

    sig = subprocess.run([os.path.join(env["SystemRoot"], "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
                          "-NoProfile", "-Command",
                          "$s = Get-AuthenticodeSignature -LiteralPath $env:CHECK_FILE; "
                          "Write-Output ([string]$s.Status + ' / ' + [string]$s.SignerCertificate.Subject)"],
                         env=dict(os.environ, CHECK_FILE=str(helper / "python" / "pythonw.exe")),
                         capture_output=True, text=True, timeout=60)
    print("      pythonw.exe signature, for information: " + (sig.stdout.strip() or sig.stderr.strip()[:200]))

    # 3. The repository's own conversation tests, on the bundled copy.
    r = subprocess.run([str(helper / "python" / "python.exe"), "-c", UNIT, str(REPO)], env=env, cwd=str(REPO),
                       capture_output=True, text=True, timeout=900)
    (report / "unit-tests.log").write_text(r.stdout + "\n" + r.stderr, encoding="utf-8")
    tail = " | ".join((r.stderr or "").strip().splitlines()[-4:])
    check("The conversation tests pass on the bundled copy with the bundled Python",
          r.returncode == 0 and inside(r.stdout.split("testing", 1)[-1].strip().splitlines()[0], helper), tail)
    print("      " + tail)
    print("      " + " ".join(line for line in r.stdout.splitlines() if line.startswith("COUNT")))
    if r.returncode != 0:
        lines, show = r.stderr.splitlines(), []
        for i, line in enumerate(lines):
            if line.startswith(("ERROR:", "FAIL:")):
                show += lines[i:i + 40] + ["..."]
        print("\n".join(show[:200]))

    # 4. The player's double-click.
    csc = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Microsoft.NET" / "Framework64" / "v4.0.30319" / "csc.exe"
    src = scratch / "fake_game.cs"
    src.write_text(FAKE_GAME_CS, encoding="ascii")
    # Laid out as Unreal lays a build out: a small starter at the top, the real program below.
    # This starter is harsher than Unreal's: it does not wait, so only the launcher's own
    # watch on the real program keeps the helper alive.
    real = game_dir / "Nocturne" / "Binaries" / "Win64" / "Nocturne-Win64-Shipping.exe"
    real.parent.mkdir(parents=True)
    starter = scratch / "starter.cs"
    starter.write_text(STARTER_CS, encoding="ascii")
    r = subprocess.run([str(csc), "/nologo", "/target:winexe", f"/out:{real}", str(src)],
                       capture_output=True, text=True, timeout=120)
    r2 = subprocess.run([str(csc), "/nologo", "/target:winexe", f"/out:{game_dir / 'Nocturne.exe'}", str(starter)],
                        capture_output=True, text=True, timeout=120)
    if not check("A stand-in game was made (starter and real program)", r.returncode == 0 and r2.returncode == 0,
                 r.stdout + r.stderr + r2.stdout + r2.stderr):
        return finish(report)
    out = scratch / "game-said.txt"
    env2 = dict(env, NOCTURNE_FAKE_OUT=str(out))
    subprocess.run([env["COMSPEC"], "/c", str(game_dir / "Play Nocturne.cmd"), "-windowed"],
                   env=env2, cwd=str(scratch), timeout=60)
    deadline = time.time() + 90
    while not out.exists() and time.time() < deadline:
        time.sleep(0.5)
    said = out.read_text() if out.exists() else ""
    log_file = Path(env["LOCALAPPDATA"]) / "Nocturne" / "helper.log"
    port = next((int(line.split()[1]) for line in said.splitlines() if line.startswith("port ") and line.split()[1].isdigit()), 0)
    check("Play Nocturne.cmd starts the game and hands it the helper's port", port > 0, said or "the stand-in game wrote nothing")
    check("The game's own switches reach it", "arg -windowed" in said, said)
    check("The game gets answers from the helper", "\nok" in said, said)
    check("The helper outlasts Unreal's starter and serves the real game program", "still-there" in said, said)
    gone = False
    deadline = time.time() + 60
    while port and time.time() < deadline:
        if not port_open(port):
            gone = True
            break
        time.sleep(1)
    log = log_file.read_text(encoding="utf-8") if log_file.exists() else ""
    (report / "helper.log").write_text(log, encoding="utf-8")
    check("The helper is gone once the game has closed", gone and "closing the helper" in log, log[-600:])
    first = log.splitlines()[0] if log else ""
    check("The launcher ran on the bundled Python, with no window",
          "pythonw.exe" in first.lower() and str(helper).lower() in first.lower(), first)
    return finish(report)


def finish(report: Path) -> int:
    ok = all(c["ok"] for c in CHECKS)
    (report / "result.json").write_text(json.dumps({"pass": ok, "checks": CHECKS}, indent=1), encoding="utf-8")
    print()
    print("PASS" if ok else "FAIL", f"({sum(c['ok'] for c in CHECKS)} of {len(CHECKS)} checks)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
