import os
import subprocess
from pathlib import Path

RAIW = Path(__file__).resolve().parents[1] / "skills" / "ai-watermark-removal" / "scripts" / "raiw"


def fake_bin(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls.log"
    for name in ("uv", "remove-ai-watermarks"):
        tool = bin_dir / name
        tool.write_text(f'#!/usr/bin/env bash\necho "{name} $*" >> "{log}"\n')
        tool.chmod(0o755)
    env = dict(os.environ, PATH=f"{bin_dir}:/usr/bin:/bin")
    return env, log


def run(args, env):
    return subprocess.run([str(RAIW), *args], env=env, capture_output=True, text=True)


def test_ordinary_call_does_not_upgrade(tmp_path):
    env, log = fake_bin(tmp_path)
    result = run(["identify", "in.png", "--json"], env)
    assert result.returncode == 0
    assert log.read_text().splitlines() == ["remove-ai-watermarks identify in.png --json"]


def test_self_update_upgrades_only_when_asked(tmp_path):
    env, log = fake_bin(tmp_path)
    result = run(["--self-update"], env)
    assert result.returncode == 0
    assert log.read_text().splitlines() == ["uv tool upgrade --no-config remove-ai-watermarks"]


def test_modifying_command_needs_output(tmp_path):
    env, log = fake_bin(tmp_path)
    result = run(["metadata", "in.png", "--remove"], env)
    assert result.returncode == 64
    assert not log.exists()
