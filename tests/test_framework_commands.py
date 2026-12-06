from __future__ import annotations

import pathlib
import re

SKILLS = pathlib.Path(__file__).resolve().parents[1] / "skills"
HARNESS_TOOLS = {
    "subagent", "run_in_background", "web_fetch", "web_search", "WebFetch", "WebSearch", "TodoWrite", "todo_write",
    "send_message", "wait_agent", "spawn_agent", "apply_patch", "update_plan", "computer_use", "$skill-installer",
}
CLIS = "claude|codex|hermes|opencode|gemini|cursor-agent|goose|aider|crush|droid|qwen|kimi"
FRAMEWORK_CLI = re.compile(rf"^\s*(?:\$\s*)?({CLIS})\s+\S")
ARGV_CLI = re.compile(rf"[\[(]\s*[\"']({CLIS})[\"']")
ALLOWED = {
    ("remote-machine-access/SKILL.md", "opencode pair --remote"): "steers OpenCode through OpenCode's own pairing",
}


def code_pieces(text: str):
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            yield number, line
        else:
            for span in re.findall(r"`([^`\n]+)`", line):
                yield number, span


def hits():
    found = []
    for path in sorted(SKILLS.glob("*/**/*.md")):
        rel = path.relative_to(SKILLS).as_posix()
        for number, piece in code_pieces(path.read_text(encoding="utf-8")):
            if piece.strip() in HARNESS_TOOLS or FRAMEWORK_CLI.match(piece):
                if not any(rel == f and snippet in piece for f, snippet in ALLOWED):
                    found.append(f"{rel}:{number}: {piece.strip()}")
    for path in sorted(p for p in SKILLS.glob("*/*/*") if p.parent.name in ("scripts", "templates") and p.is_file()):
        rel = path.relative_to(SKILLS).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if FRAMEWORK_CLI.match(line) or ARGV_CLI.search(line):
                found.append(f"{rel}:{number}: {line.strip()}")
    return found


def test_no_skill_calls_a_command_only_one_agent_framework_ships():
    found = hits()
    assert not found, "say what the step does and let each harness use its own tool:\n" + "\n".join(found)


def test_every_allowed_exception_is_still_there():
    for rel, snippet in ALLOWED:
        assert snippet in (SKILLS / rel).read_text(encoding="utf-8"), (rel, snippet)
