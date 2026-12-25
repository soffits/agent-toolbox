from __future__ import annotations

import http.server
import json
import pathlib
import subprocess
import sys
import threading

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "probe.py"
KEY = "probe-test-key"


class FakeProvider(http.server.BaseHTTPRequestHandler):
    seen: list[dict] = []

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeProvider.seen.append({"path": self.path, "auth": self.headers.get("Authorization"),
                                  "x-api-key": self.headers.get("x-api-key"), "body": body})
        if body["model"] == "moved":
            self.send_response(302)
            self.send_header("Location", "https://elsewhere.example/v1/chat/completions")
            self.end_headers()
            return
        if body["model"] == "gateway":
            raw = b"<html><title>502 Bad Gateway</title></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(raw)
            return
        if body["model"] == "listy":
            self.reply(200, ["ok"])
        elif body["model"] == "echo":
            self.reply(200, {"choices": [{"message": {"content": f"your key is {KEY}"}}], "usage": {}})
        elif body["model"] == "missing":
            self.reply(404, {"error": {"message": f"model not found for key {KEY}"}})
        elif self.path.endswith("/messages"):
            self.reply(200, {"content": [{"type": "text", "text": "ok"}], "usage": {"input_tokens": 9, "output_tokens": 1}})
        else:
            reasoning = 0 if body.get("reasoning_effort") == "max" else 12
            self.reply(200, {"choices": [{"message": {"content": "ok"}}],
                             "usage": {"prompt_tokens": 9, "completion_tokens": 3,
                                       "completion_tokens_details": {"reasoning_tokens": reasoning}}})

    def reply(self, code, data):
        raw = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


@pytest.fixture
def base():
    FakeProvider.seen = []
    server = http.server.HTTPServer(("127.0.0.1", 0), FakeProvider)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/prefix/v1"
    server.shutdown()


def probe(tmp_path, *args):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "TEST_KEY": KEY}
    return subprocess.run([sys.executable, str(SCRIPT), "--key-env", "TEST_KEY", *args],
                          capture_output=True, text=True, env=env, timeout=60)


def test_help_names_its_options():
    out = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert out.returncode == 0
    for option in ("--base", "--protocol", "--model", "--key-env", "--key-file", "--reasoning-effort", "--config"):
        assert option in out.stdout


def test_openai_table_reasoning_levels_and_config_digest(tmp_path, base):
    config = tmp_path / "client.json"
    config.write_text("{}")
    out = probe(tmp_path, "--base", base, "--protocol", "openai", "--model", "m1",
                "--reasoning-effort", "high", "--reasoning-effort", "max", "--config", str(config))
    assert out.returncode == 0, out.stderr
    assert [s["path"] for s in FakeProvider.seen] == ["/prefix/v1/chat/completions"] * 2
    assert FakeProvider.seen[0]["auth"] == f"Bearer {KEY}"
    lines = out.stdout.splitlines()
    assert "unchanged" in lines[-1] and lines[0].startswith("config sha256 before")
    high, low = [line.split() for line in lines if line.startswith("m1")]
    assert high[:4] == ["m1", "high", "200", "12"] and low[:4] == ["m1", "max", "200", "0"]
    assert KEY not in out.stdout + out.stderr


def test_the_table_is_headed_by_the_protocol_and_base(tmp_path, base):
    for protocol in ("openai", "anthropic"):
        out = probe(tmp_path, "--base", base, "--protocol", protocol, "--model", "m1")
        lines = out.stdout.splitlines()
        assert lines[0] == f"protocol {protocol}, base {base}" and lines[1].startswith("model")


def test_the_key_is_masked_in_a_reply_and_in_a_base_that_holds_it(tmp_path, base):
    out = probe(tmp_path, "--base", base, "--protocol", "openai", "--model", "echo")
    assert out.returncode == 0 and "your key is <key>" in out.stdout
    assert KEY not in out.stdout + out.stderr
    out = probe(tmp_path, "--base", f"{base}/{KEY}", "--protocol", "openai", "--model", "m1")
    assert out.returncode == 0 and "/prefix/v1/<key>" in out.stdout.splitlines()[0]
    assert KEY not in out.stdout + out.stderr


def test_anthropic_headers(tmp_path, base):
    out = probe(tmp_path, "--base", base, "--protocol", "anthropic", "--model", "c1")
    assert out.returncode == 0
    assert FakeProvider.seen[0]["path"] == "/prefix/v1/messages" and FakeProvider.seen[0]["x-api-key"] == KEY


def test_anthropic_refuses_a_reasoning_effort_it_would_not_send(tmp_path, base):
    out = probe(tmp_path, "--base", base, "--protocol", "anthropic", "--model", "c1", "--reasoning-effort", "high")
    assert out.returncode == 2 and "--reasoning-effort" in out.stderr
    assert FakeProvider.seen == []


def test_errors_are_sanitised_and_redirects_not_followed(tmp_path, base):
    out = probe(tmp_path, "--base", base, "--protocol", "openai", "--model", "missing", "--model", "moved")
    assert out.returncode == 1
    assert KEY not in out.stdout and "model not found for key <key>" in out.stdout
    assert "redirect to elsewhere.example; stopped" in out.stdout
    assert len(FakeProvider.seen) == 2


@pytest.mark.parametrize("model, note", [("gateway", "reply is not JSON"), ("listy", "not a JSON object")])
def test_a_200_that_is_not_a_model_reply_fails(tmp_path, base, model, note):
    out = probe(tmp_path, "--base", base, "--protocol", "openai", "--model", model)
    assert out.returncode == 1 and "Traceback" not in out.stderr, out.stderr
    row = [line for line in out.stdout.splitlines() if line.startswith(model)][0]
    assert row.split()[2] == "200" and note in row


def run_bare(tmp_path, *args):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "TEST_KEY": KEY}
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=60)


@pytest.mark.parametrize("case", ["empty key file", "missing key file", "missing config"])
def test_unreadable_inputs_stop_before_any_request(tmp_path, base, case):
    empty = tmp_path / "empty.key"
    empty.write_bytes(b"")
    key_args = {"empty key file": ["--key-file", str(empty)], "missing key file": ["--key-file", str(tmp_path / "nope.key")],
                "missing config": ["--key-env", "TEST_KEY", "--config", str(tmp_path / "nope.json")]}[case]
    out = run_bare(tmp_path, "--base", base, "--protocol", "openai", "--model", "m1", *key_args)
    assert out.returncode == 2 and "Traceback" not in out.stderr, out.stderr
    assert len(out.stderr.strip().splitlines()) == 1 and out.stdout == ""
    assert FakeProvider.seen == []


def test_probe_is_executable_and_help_says_why_it_sends_a_browser_user_agent():
    import os
    assert os.access(SCRIPT, os.X_OK) and SCRIPT.read_text().startswith("#!")
    out = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert "User-Agent" in out.stdout
