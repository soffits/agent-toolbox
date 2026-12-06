from __future__ import annotations

import pathlib
import subprocess
import sys

SKILLS = pathlib.Path(__file__).resolve().parents[1] / "skills"


def run(script, tmp_path, *args):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "AGENT_TOOLBOX_CONFIG": str(tmp_path / "missing.toml")}
    return subprocess.run([sys.executable, str(SKILLS / script), *args], capture_output=True, text=True, env=env)


def test_scripts_start_without_a_config_file(tmp_path):
    for script in ("image-generation/scripts/gen-image.py", "ai-watermark-removal/scripts/naturalize.py"):
        out = run(script, tmp_path, "--help")
        assert out.returncode == 0 and "usage" in out.stdout, (script, out.stderr[-300:])


def test_image_script_names_the_missing_settings(tmp_path):
    prompt = tmp_path / "p.txt"
    prompt.write_text("a cat")
    out = run("image-generation/scripts/gen-image.py", tmp_path, "--prompt-file", str(prompt), "--out", str(tmp_path / "o.png"))
    assert out.returncode != 0 and "[image]" in out.stderr


def test_image_script_reads_its_env_file_next_to_the_config(tmp_path, monkeypatch):
    env_file = tmp_path / "api.env"
    env_file.write_text("MY_KEY=secret\n")
    config = tmp_path / "toolbox.toml"
    config.write_text('[image]\napi_base = "http://127.0.0.1:9"\napi_key_env = "MY_KEY"\nenv_file = "api.env"\n')
    prompt = tmp_path / "p.txt"
    prompt.write_text("a cat")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "AGENT_TOOLBOX_CONFIG": str(config)}
    out = subprocess.run([sys.executable, str(SKILLS / "image-generation/scripts/gen-image.py"), "--prompt-file", str(prompt),
                          "--out", str(tmp_path / "o.png")], capture_output=True, text=True, env=env)
    assert "not configured" not in out.stderr and "secret" not in out.stdout + out.stderr
