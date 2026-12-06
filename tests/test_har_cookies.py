import json
import stat
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "x-twitter" / "scripts" / "har_cookies.py"


def write_har(path):
    entry = {
        "startedDateTime": "2026-01-01T00:00:00Z",
        "request": {
            "url": "https://x.com/i/api/graphql/home",
            "headers": [{"name": "Cookie", "value": "auth_token=AAA; ct0=BBB; lang=en"}],
        },
    }
    path.write_text(json.dumps({"log": {"entries": [entry]}}))


def test_existing_files_are_rewritten_private(tmp_path):
    har = tmp_path / "x.har"
    write_har(har)
    out = tmp_path / "out"
    out.mkdir()
    old = out / "auth_token"
    old.write_text("stale")
    old.chmod(0o644)
    result = subprocess.run([sys.executable, str(SCRIPT), str(har), str(out)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "AAA" not in result.stdout and "BBB" not in result.stdout
    for name, value in (("auth_token", "AAA"), ("ct0", "BBB"), ("cookie-header", "auth_token=AAA; ct0=BBB; lang=en")):
        path = out / name
        assert path.read_text() == value
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
