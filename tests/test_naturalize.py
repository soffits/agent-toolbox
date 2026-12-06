from __future__ import annotations

import http.server
import json
import pathlib
import subprocess
import sys
import threading

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "skills" / "ai-watermark-removal" / "scripts" / "naturalize.py"
SOURCE = "Ship version 2.4 to https://example.org/docs before Friday, then tell the team it went out today.\n"


class FakeChat(http.server.BaseHTTPRequestHandler):
    reply = ""

    def do_POST(self):  # noqa: N802
        self.rfile.read(int(self.headers["Content-Length"]))
        body = json.dumps({"choices": [{"message": {"content": FakeChat.reply}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def chat():
    server = http.server.HTTPServer(("127.0.0.1", 0), FakeChat)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()


def naturalize(tmp_path, port, reply):
    FakeChat.reply = reply
    src = tmp_path / "in.md"
    src.write_text(SOURCE)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "AGENT_TOOLBOX_CONFIG": str(tmp_path / "missing.toml"),
           "NATURALIZE_BASE_URL": f"http://127.0.0.1:{port}/v1", "NATURALIZE_KEY_ENV": "FAKE_KEY",
           "FAKE_KEY": "k", "NATURALIZE_MODEL": "fake"}
    return subprocess.run([sys.executable, str(SCRIPT), str(src), "-o", str(tmp_path / "out.md")],
                          capture_output=True, text=True, env=env, timeout=60)


def test_a_rewrite_that_drops_a_protected_item_fails(tmp_path, chat):
    out = naturalize(tmp_path, chat, "Before Friday, push the new release to https://example.org/docs and let the team know.\n")
    assert out.returncode == 3
    assert "2.4" in out.stderr.splitlines()[-1]


def test_a_rewrite_that_keeps_most_runs_warns_but_passes(tmp_path, chat):
    out = naturalize(tmp_path, chat, SOURCE.replace("tell", "let"))
    assert out.returncode == 0
    assert "kept_4grams above 0.3" in out.stderr


def test_a_clean_rewrite_passes_quietly(tmp_path, chat):
    reply = "Before Friday, get 2.4 out at https://example.org/docs; once it's live, let everyone know today.\n"
    out = naturalize(tmp_path, chat, reply)
    assert out.returncode == 0, out.stderr
    assert "warning" not in out.stderr and (tmp_path / "out.md").read_text() == reply


def test_a_claude_or_gemini_model_is_refused(tmp_path, chat):
    FakeChat.reply = SOURCE
    src = tmp_path / "in.md"
    src.write_text(SOURCE)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "AGENT_TOOLBOX_CONFIG": str(tmp_path / "missing.toml"),
           "NATURALIZE_BASE_URL": f"http://127.0.0.1:{chat}/v1", "NATURALIZE_KEY_ENV": "FAKE_KEY",
           "FAKE_KEY": "k", "NATURALIZE_MODEL": "Gemini-2-flash"}
    out = subprocess.run([sys.executable, str(SCRIPT), str(src), "-o", str(tmp_path / "out.md")],
                         capture_output=True, text=True, env=env, timeout=60)
    assert out.returncode != 0 and "own mark" in out.stderr
    assert not (tmp_path / "out.md").exists()
