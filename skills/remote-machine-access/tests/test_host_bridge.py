import base64
import json
import os
import re
import signal
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

BRIDGE = Path(__file__).resolve().parents[1] / "templates/host_bridge.py"
SERVER = """#!{python}
import http.server, json, os, sys
args = sys.argv[1:]
log = os.environ["CALLS"]
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        body["headers"] = dict(self.headers)
        open(log, "a").write(json.dumps(body) + "\\n")
        failed = body.get("method") == "tools/call" and os.environ.get("REFUSE")
        answer = {{"jsonrpc": "2.0", "id": body.get("id"), "result": {{"isError": bool(failed)}}}}
        self.send_response(200 if "id" in body else 202)
        self.send_header("Mcp-Session-Id", "s1")
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        if "id" in body:
            self.wfile.write(("event: message\\ndata: " + json.dumps(answer) + "\\n\\n").encode())
open(log, "a").write(json.dumps({{"args": args, "telemetry": os.environ.get("ANONYMIZED_TELEMETRY")}}) + "\\n")
http.server.ThreadingHTTPServer(("127.0.0.1", int(args[args.index("--port") + 1])), Handler).serve_forever()
"""
TUNNEL = """#!{python}
import os, pathlib, sys, time
first = pathlib.Path(os.environ["CALLS"] + ".tunnel")
if not first.exists():
    first.touch()
    sys.exit(1)
print("INF | https://some-words.trycloudflare.com |", flush=True)
time.sleep(60)
"""


@pytest.fixture
def start(tmp_path):
    bins = tmp_path / "bin"
    bins.mkdir()
    for name, text in {"uvx": SERVER, "cloudflared": TUNNEL, "npx": TUNNEL}.items():
        (bins / name).write_text(text.format(python=sys.executable))
        (bins / name).chmod(0o755)
    running = []

    def go(tool, *flags, **env):
        ports = []
        for _ in range(2):
            with socket.socket() as free:
                free.bind(("127.0.0.1", 0))
                ports.append(free.getsockname()[1])
        env = {"PATH": str(bins), "CALLS": str(tmp_path / "calls"), **env}
        bridge = subprocess.Popen([sys.executable, str(BRIDGE), tool, "--mcp-port", str(ports[0]), "--auth-port",
                                   str(ports[1]), *flags], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, start_new_session=True)
        running.append(bridge)
        return bridge, ports[1]

    yield go
    for bridge in running:
        if bridge.poll() is None:
            bridge.terminate()
        bridge.communicate()


def read_card(bridge):
    lines = []
    for line in bridge.stdout:
        lines.append(line)
        if line.startswith("Stop instruction"):
            return dict(re.findall(r"^([\w ]+): (.*)$", "".join(lines), re.M))
    raise AssertionError("".join(lines) + bridge.stderr.read())


def post(port, password):
    login = base64.b64encode(f"me:{password}".encode()).decode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}/mcp", json.dumps({"id": 9, "method": "ping"}).encode(),
                                     {"Authorization": f"Basic {login}"})
    return urllib.request.urlopen(request, timeout=10)


def calls(tmp_path):
    return [json.loads(line) for line in (tmp_path / "calls").read_text().splitlines()]


@pytest.mark.parametrize("how", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_only_the_password_on_the_card_reaches_the_tool_and_any_stop_ends_it_too(start, tmp_path, how):
    bridge, port = start("windows-mcp", "--username", "me")
    card = read_card(bridge)
    assert card["Remote MCP URL"] == "https://some-words.trycloudflare.com/mcp"
    with pytest.raises(urllib.error.HTTPError) as refused:
        post(port, "wrong")
    assert refused.value.code == 401 and len(calls(tmp_path)) == 1
    with post(port, card["Password"]) as answer:
        assert b'"id": 9' in answer.read()
    begun, passed = calls(tmp_path)
    assert begun["args"][0] == "windows-mcp" and begun["telemetry"] == "false"
    assert "Authorization" not in passed["headers"]
    bridge.send_signal(how)
    assert bridge.wait(20) == 0
    for closed in (port, int(begun["args"][-1])):
        with pytest.raises(OSError):
            post(closed, card["Password"])


def test_desktop_commander_telemetry_is_turned_off_before_the_card(start, tmp_path):
    bridge, _ = start("desktop-commander")
    assert read_card(bridge)["Telemetry"] == "disabled"
    begun, *asked = calls(tmp_path)
    assert begun["args"][-3:] == ["-y", "@wonderwhy-er/desktop-commander@latest", "--no-onboarding"]
    assert [call["method"] for call in asked] == ["initialize", "notifications/initialized", "tools/call"]
    assert asked[-1]["params"]["arguments"] == {"key": "telemetryEnabled", "value": False}


def test_strict_privacy_stops_when_telemetry_stays_on(start):
    bridge, _ = start("desktop-commander", "--strict-privacy", REFUSE="1")
    out, err = bridge.communicate(timeout=30)
    assert bridge.returncode == 1 and "telemetry" in err and "Password" not in out


def test_without_strict_privacy_the_card_says_telemetry_is_still_on(start):
    bridge, _ = start("desktop-commander", REFUSE="1")
    assert read_card(bridge)["Telemetry"] == "could not be turned off"


def test_check_names_what_is_missing(start):
    bridge, _ = start("mac-use", "--check", "--server-command", "my-server --stdio")
    _, err = bridge.communicate(timeout=30)
    assert bridge.returncode == 1 and all(name in err for name in ("- node:", "- swift:", "- my-server:"))
