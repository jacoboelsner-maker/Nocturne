"""A stand-in for the Unreal editor's unreal-mcp server, for testing the build scripts without Unreal.

    python tests/ci/fake_unreal_mcp.py --port 8765 [--project Nocturne] [--fail-test flythrough]

It answers the three calls tools/mcp.ps1 makes (initialize, the initialized notice, tools/call
execute_python). For execute_python it does what the real test scripts would leave behind:
a result file at OUT_FILE with canned checks, a small PNG per screenshot, and the result again as
the tool's answer in the real editor's shape, {"returnValue": "<the result as text>"}. It runs no Unreal
code, so it proves the scripts' plumbing and reports, never the game.
"""
import argparse
import ast
import base64
import json
import re
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
ARGS = None


def py_value(script: str, name: str):
    m = re.search(r"^%s = (.+)$" % name, script, re.M)
    if not m:
        return None
    try:
        return ast.literal_eval(m.group(1).strip())
    except Exception:
        return None


def checks(names, fail=()):
    return [{"name": n, "ok": n not in fail, "detail": "stand-in"} for n in names]


def run_script(script: str) -> str:
    out_file = py_value(script, "OUT_FILE")
    shot_dir = py_value(script, "SHOT_DIR")
    out_dir = py_value(script, "OUT_DIR")
    shots = py_value(script, "SHOTS")
    if out_dir and shots:                                   # tools/unreal/capture_pie.py
        os.makedirs(out_dir, exist_ok=True)
        for s in shots:
            open(os.path.join(out_dir, s["name"] + ".png"), "wb").write(PNG)
        return ", ".join(s["name"] for s in shots)
    if not out_file:
        return "ok"
    if "Frame rate per room and per graphics preset" in script:
        m = re.search(r"INPUTS = _json\.loads\(r\'\'\'(.*?)\'\'\'\)", script, re.S)
        inputs = json.loads(m.group(1))
        slow = ARGS.fail_test == "perf-rooms"
        base = {"Performance": 140.0, "Balanced": 120.0, "Quality": 90.0, "Cinematic": 52.0}
        samples = []
        built = [v for v in inputs["views"] if v["room"] != "study"]         # the stand-in level has no study
        not_built = [{"room": v["room"], "view": v["name"]} for v in inputs["views"] if v["room"] == "study"]
        for p in inputs["presets"]:
            for i, v in enumerate(built):
                fps = base.get(p["name"], 100.0) - i
                if slow and p["name"] == inputs["required"] and v["room"] == "lemon walk":
                    fps = 48.0
                samples.append({"preset": p["name"], "room": v["room"], "view": v["name"], "average": fps,
                                "one_percent_low": fps - 12, "worst_frame_ms": 19.5, "median_frame_ms": round(1000 / fps, 2), "frames": int(fps * 5)})
        req = [s for s in samples if s["preset"] == inputs["required"]]
        res = {"checks": [{"name": "%s, %s" % (s["room"], s["view"]), "ok": s["average"] >= 59.5, "detail": "stand-in"} for s in req],
               "samples": samples, "not_built": not_built, "target_fps": inputs["target_fps"], "required": inputs["required"],
               "view": {"width": 1600, "height": 900}, "settings_restored": True}
        res["pass"] = all(c["ok"] for c in res["checks"])
        open(out_file, "w").write(json.dumps(res, indent=1))
        return json.dumps({"pass": res["pass"], "samples": len(samples)})
    if "Frame-rate fly-through" in script:
        test, bad = "flythrough", ARGS.fail_test == "flythrough"
        fps = 41.0 if bad else 118.0
        res = {"checks": checks(["The game starts", "Average frame rate over the fly-through is 60 fps or better"],
                                ["Average frame rate over the fly-through is 60 fps or better"] if bad else []),
               "view": {"width": 1600, "height": 600},
               "fps": {"frames": 3500, "seconds": 30.0, "average": fps, "one_percent_low": fps - 20, "worst_frame_ms": 14.2,
                       "median_frame_ms": 8.4, "percent_under_target": 0.1},
               "legs": [{"name": "parlor", "average": fps, "one_percent_low": fps - 20, "worst_frame_ms": 14.2},
                        {"name": "terrace", "average": fps + 2, "one_percent_low": fps - 18, "worst_frame_ms": 12.0}]}
    elif "M3 evidence test" in script:
        test = "evidence"
        res = {"checks": checks(["Interact opens the examine view", "Closing the examine view works",
                                 "The player can walk again afterwards"], ["Closing the examine view works"])}
    elif "walk-coverage" in script:
        test = "walk-fps"
        res = {"checks": checks(["Ground under every floor grid point", "Average frame rate is 60 fps or better"]),
               "fps": {"average": 117.7, "frames": 589, "seconds": 5.01, "worst_frame_ms": 13.0}}
    else:
        test = "play"
        res = {"checks": checks(["PIE starts with the detective pawn", "Typed line gets a canned reply"],
                                ["Typed line gets a canned reply"] if ARGS.fail_test == "play" else [])}
    res["pass"] = all(c["ok"] for c in res["checks"])
    if ARGS.fail_test == "hang-" + test:
        return "ERROR: stand-in for a test that never came back"
    if shot_dir:
        os.makedirs(shot_dir, exist_ok=True)
        open(os.path.join(shot_dir, "01-" + test + ".png"), "wb").write(PNG)
    if not ARGS.no_out_file:
        open(out_file, "w").write(json.dumps(res, indent=1))
    return json.dumps({"returnValue": json.dumps(res, indent=1)})   # the real tool's shape: the last value, as text, inside JSON


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, body, status=200, headers=()):
        data = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        method = req.get("method")
        if method == "initialize":
            return self.reply({"jsonrpc": "2.0", "id": req.get("id"), "result": {
                "protocolVersion": "2025-06-18", "capabilities": {}, "serverInfo": {"name": "fake-unreal-mcp", "version": "1"},
                "_meta": {"com.epicgames.unrealengine/instance": {"projectName": ARGS.project}}}},
                headers=[("Mcp-Session-Id", "fake-session")])
        if method == "notifications/initialized":
            return self.reply(None, 202)
        if method == "tools/call":
            a = req["params"]["arguments"]
            script = a.get("arguments", {}).get("script", {}).get("content", "")
            try:
                text, is_error = run_script(script), False
            except Exception as e:                           # a fault in this stand-in, reported like a tool error
                text, is_error = "fake server fault: %r" % e, True
            return self.reply({"jsonrpc": "2.0", "id": req.get("id"),
                               "result": {"content": [{"type": "text", "text": text}], "isError": is_error}})
        self.reply({"jsonrpc": "2.0", "id": req.get("id"), "error": {"code": -32601, "message": "unknown method"}})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--project", default="Nocturne")
    ap.add_argument("--fail-test", default="", help="play, flythrough, perf-rooms, or hang-<test id>")
    ap.add_argument("--no-out-file", action="store_true",
                    help="leave no result file, as the real editor did on the PC: the result is only in what the tool returns")
    ARGS = ap.parse_args()
    HTTPServer(("127.0.0.1", ARGS.port), Handler).serve_forever()
