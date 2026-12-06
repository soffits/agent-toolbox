#!/usr/bin/env python3
"""Check GitHub Actions workflows against the CI-minutes budget rules.

Usage:
  python3 workflow-budget-lint.py [PATH ...] [--default-branch NAME]

PATH is a workflow file or a folder of them (default: .github/workflows).
Rules, each reported as "<file>: <problem>":
  - every job has `timeout-minutes` (the default is six hours); jobs that call
    a reusable workflow (`uses:`) are exempt, since GitHub doesn't allow the key there;
  - `push` runs only on the default branch: a `branches` filter naming only it,
    or a tags-only trigger; `branches-ignore` and an unfiltered `push` fail;
  - a workflow triggered by `push` or `pull_request` has a top-level `concurrency`
    whose group contains the ref (`github.ref`, `github.ref_name`, `github.head_ref`
    or the PR number)
    and `cancel-in-progress` that isn't false.
The default branch is --default-branch, else origin/HEAD of the git checkout the
first PATH is in, else `main`. Exits 0 when clean, 1 when a rule fails, 2 on a
file it can't read. Standard library only; it reads the YAML subset workflows use
(block maps and lists, flow lists, also over several lines, block scalars), not anchors or flow maps.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

REF_IN_GROUP = re.compile(r"github\.(ref|ref_name|head_ref)\b|pull_request\.number|github\.event\.number")


def lines_of(text: str) -> list[tuple[int, str]]:
    out = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            out.append((-1, raw))
            continue
        out.append((len(raw) - len(raw.lstrip(" ")), raw.strip()))
    return out


def strip_comment(value: str) -> str:
    quote = None
    for i, ch in enumerate(value):
        if ch in "'\"" and quote in (None, ch):
            quote = None if quote else ch
        elif ch == "#" and quote is None and (i == 0 or value[i - 1] in " \t"):
            return value[:i].rstrip()
    return value


def scalar(value: str):
    value = strip_comment(value).strip()
    if value.startswith("[") and value.endswith("]"):
        return [scalar(v) for v in value[1:-1].split(",") if v.strip()]
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


class Parser:
    def __init__(self, text: str):
        self.lines = lines_of(text)
        self.i = 0

    def skip_blank(self):
        while self.i < len(self.lines) and self.lines[self.i][0] < 0:
            self.i += 1

    def peek_indent(self) -> int:
        self.skip_blank()
        return self.lines[self.i][0] if self.i < len(self.lines) else -1

    def block_scalar(self, parent: int) -> str:
        body = []
        while self.i < len(self.lines):
            indent, content = self.lines[self.i]
            if indent >= 0 and indent <= parent:
                break
            body.append(content)
            self.i += 1
        return "\n".join(body)

    def flow_list(self, start: str) -> str:
        parts = [start]
        while self.i < len(self.lines) and not parts[-1].endswith("]"):
            indent, content = self.lines[self.i]
            self.i += 1
            if indent >= 0:
                parts.append(strip_comment(content).strip())
        return " ".join(parts)

    def value_after(self, rest: str, indent: int):
        rest = strip_comment(rest).strip()
        if rest[:1] in ("|", ">"):
            return self.block_scalar(indent)
        if rest.startswith("[") and not rest.endswith("]"):
            return scalar(self.flow_list(rest))
        if rest:
            return scalar(rest)
        child = self.peek_indent()
        if child > indent or (child == indent and self.lines[self.i][1].startswith("- ")):
            return self.parse(child)
        return None

    def parse(self, indent: int):
        self.skip_blank()
        if self.i < len(self.lines) and self.lines[self.i][1].startswith("-"):
            return self.parse_list(indent)
        return self.parse_map(indent)

    def parse_map(self, indent: int, first: str | None = None) -> dict:
        result: dict = {}
        while True:
            if first is None:
                if self.peek_indent() > indent:
                    self.i += 1
                    continue
                if self.peek_indent() != indent or self.lines[self.i][1].startswith("- "):
                    return result
                content = self.lines[self.i][1]
                self.i += 1
            else:
                content, first = first, None
            key, sep, rest = content.partition(":")
            if not sep:
                continue
            result[scalar(key)] = self.value_after(rest, indent)

    def parse_list(self, indent: int) -> list:
        result = []
        while self.peek_indent() == indent and self.lines[self.i][1].startswith("-"):
            content = self.lines[self.i][1][1:].strip()
            self.i += 1
            if not content:
                result.append(self.parse(self.peek_indent()))
            elif re.match(r"^[\"']?[\w.-]+[\"']?\s*:(\s|$)", content):
                result.append(self.parse_map(indent + 2, first=content))
            else:
                result.append(scalar(content))
        return result


def triggers(doc: dict) -> dict:
    on = doc.get("on", doc.get("true"))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {name: None for name in on}
    return on if isinstance(on, dict) else {}


def as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def problems(doc: dict, default_branch: str) -> list[str]:
    found = []
    on = triggers(doc)
    if "push" in on:
        push = on["push"] if isinstance(on["push"], dict) else {}
        branches = as_list(push.get("branches"))
        if push.get("branches-ignore") is not None:
            found.append("push uses branches-ignore; filter `branches` to the default branch")
        elif branches:
            others = [b for b in branches if b != default_branch]
            if others:
                found.append(f"push runs on branches other than {default_branch}: {', '.join(map(str, others))}")
        elif not push.get("tags"):
            found.append(f"push runs on every branch; add `branches: [{default_branch}]`")
    if "push" in on or "pull_request" in on:
        conc = doc.get("concurrency")
        if not isinstance(conc, dict):
            found.append("no top-level concurrency group with cancel-in-progress")
        else:
            if not REF_IN_GROUP.search(str(conc.get("group", ""))):
                found.append("concurrency group does not include the ref (github.ref)")
            if str(conc.get("cancel-in-progress", "false")).strip().lower() == "false":
                found.append("concurrency has no cancel-in-progress: true")
    jobs = doc.get("jobs")
    for name, job in (jobs.items() if isinstance(jobs, dict) else []):
        if isinstance(job, dict) and "uses" not in job and "timeout-minutes" not in job:
            found.append(f"job {name} has no timeout-minutes")
    return found


def detect_default_branch(start: pathlib.Path) -> str:
    folder = start if start.is_dir() else start.parent
    try:
        ref = subprocess.run(["git", "-C", str(folder), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        ref = ""
    return ref.split("/", 1)[1] if "/" in ref else "main"


def workflow_files(paths: list[pathlib.Path]) -> list[pathlib.Path]:
    files = []
    for path in paths:
        if path.is_dir():
            files += sorted(p for p in path.iterdir() if p.suffix in (".yml", ".yaml"))
        else:
            files.append(path)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", type=pathlib.Path, metavar="PATH")
    parser.add_argument("--default-branch", help="branch push may run on (default: origin/HEAD, else main)")
    args = parser.parse_args(argv)
    paths = args.paths or [pathlib.Path(".github/workflows")]
    branch = args.default_branch or detect_default_branch(paths[0])
    status = 0
    for file in workflow_files(paths):
        try:
            doc = Parser(file.read_text(encoding="utf-8")).parse(0)
        except OSError as exc:
            print(f"{file}: cannot read ({exc})", file=sys.stderr)
            return 2
        for problem in problems(doc if isinstance(doc, dict) else {}, branch):
            print(f"{file}: {problem}")
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
