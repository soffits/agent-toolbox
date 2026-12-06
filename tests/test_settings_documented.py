from __future__ import annotations

import pathlib
import re
import subprocess
import sys

import pytest

SKILLS = pathlib.Path(__file__).resolve().parents[1] / "skills"
SCRIPTS = sorted(p for p in SKILLS.glob("*/scripts/*") if p.is_file() and p.suffix != ".pyc"
                 and {"AGENT_TOOLBOX_CONFIG", "tomllib"} <= set(re.findall(r"\w+", p.read_text(encoding="utf-8", errors="ignore"))))
KEY_READ = re.compile(r"\b(?:cfg|conf|config|CONFIG|settings|provider)(?:\.get\(|\[)\s*[\"'](\w+)[\"']")


def documentation(script: pathlib.Path, tmp_path: pathlib.Path) -> str:
    skill = script.parents[1]
    docs = "\n".join(p.read_text(encoding="utf-8") for p in skill.rglob("*.md"))
    cmd = [sys.executable, str(script)] if script.suffix == ".py" else [str(script)]
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "AGENT_TOOLBOX_CONFIG": str(tmp_path / "missing.toml")}
    out = subprocess.run([*cmd, "--help"], capture_output=True, text=True, env=env, timeout=30)
    return docs + out.stdout + out.stderr


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: f"{p.parents[1].name}/{p.name}")
def test_every_setting_a_script_reads_is_documented(script, tmp_path):
    keys = set(KEY_READ.findall(script.read_text(encoding="utf-8")))
    assert keys, f"{script.name} parses the toolbox config but no key read was found; read it through a variable named cfg"
    docs = documentation(script, tmp_path)
    missing = sorted(k for k in keys if not re.search(rf"(?<![\w-]){k}(?![\w-])", docs))
    assert not missing, f"{script.name} reads {missing}, named neither in its --help nor in the skill's docs"
