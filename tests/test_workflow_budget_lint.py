from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LINT = ROOT / "skills/github-workflow/scripts/workflow-budget-lint.py"

GOOD = """\
name: CI
on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10  # a few times the normal run
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "jobs:"
          echo "  fake:"
  reuse:
    uses: org/repo/.github/workflows/build.yml@main
"""


def lint(tmp_path, text, *args):
    path = tmp_path / "wf.yml"
    path.write_text(text)
    return subprocess.run([sys.executable, str(LINT), str(path), "--default-branch", "main", *args],
                          capture_output=True, text=True)


def test_help_names_its_options():
    out = subprocess.run([sys.executable, str(LINT), "--help"], capture_output=True, text=True)
    assert out.returncode == 0 and "usage" in out.stdout and "--default-branch" in out.stdout


def test_a_workflow_within_budget_passes(tmp_path):
    out = lint(tmp_path, GOOD)
    assert out.returncode == 0, out.stdout


def test_the_repos_own_workflows_pass():
    out = subprocess.run([sys.executable, str(LINT), str(ROOT / ".github/workflows"), "--default-branch", "main"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout


def test_a_job_without_timeout_fails(tmp_path):
    out = lint(tmp_path, GOOD.replace("    timeout-minutes: 10  # a few times the normal run\n", ""))
    assert out.returncode == 1 and "job test has no timeout-minutes" in out.stdout


def test_push_on_every_branch_fails(tmp_path):
    text = GOOD.replace("  push:\n    branches: [main]\n    tags: [\"v*\"]\n", "  push:\n")
    out = lint(tmp_path, text)
    assert out.returncode == 1 and "push runs on every branch" in out.stdout


def test_push_on_a_feature_branch_fails(tmp_path):
    text = GOOD.replace("branches: [main]", "branches:\n      - main\n      - 'feature/**'")
    out = lint(tmp_path, text)
    assert out.returncode == 1 and "feature/**" in out.stdout


def test_a_tags_only_push_passes(tmp_path):
    text = GOOD.replace("    branches: [main]\n", "")
    assert lint(tmp_path, text).returncode == 0


def test_list_form_trigger_counts_as_unfiltered_push(tmp_path):
    text = GOOD.replace("on:\n  push:\n    branches: [main]\n    tags: [\"v*\"]\n  pull_request:\n", "on: [push, pull_request]\n")
    out = lint(tmp_path, text)
    assert out.returncode == 1 and "push runs on every branch" in out.stdout


def test_concurrency_needs_the_ref_and_cancel(tmp_path):
    out = lint(tmp_path, GOOD.replace("ci-${{ github.ref }}", "ci").replace("cancel-in-progress: true", "cancel-in-progress: false"))
    assert "does not include the ref" in out.stdout and "no cancel-in-progress" in out.stdout
    out = lint(tmp_path, GOOD.replace("concurrency:\n  group: ci-${{ github.ref }}\n  cancel-in-progress: true\n", ""))
    assert out.returncode == 1 and "no top-level concurrency" in out.stdout


def test_a_schedule_only_workflow_needs_no_concurrency(tmp_path):
    text = "on:\n  schedule:\n    - cron: '0 3 * * *'\njobs:\n  nightly:\n    runs-on: ubuntu-latest\n    timeout-minutes: 30\n    steps:\n      - run: echo\n"
    assert lint(tmp_path, text).returncode == 0


def test_a_flow_list_over_several_lines_is_read_as_a_list(tmp_path):
    text = GOOD.replace("branches: [main]", "branches: [\n      main,\n    ]  # default only")
    out = lint(tmp_path, text)
    assert out.returncode == 0, out.stdout
    out = lint(tmp_path, GOOD.replace("branches: [main]", "branches: [\n      main,\n      dev\n    ]"))
    assert out.returncode == 1 and "other than main: dev" in out.stdout


def test_a_concurrency_group_on_ref_name_passes(tmp_path):
    out = lint(tmp_path, GOOD.replace("ci-${{ github.ref }}", "ci-${{ github.ref_name }}"))
    assert out.returncode == 0, out.stdout
    assert "github.ref_name" in subprocess.run([sys.executable, str(LINT), "--help"], capture_output=True, text=True).stdout


def test_the_lint_script_is_executable_with_a_shebang():
    import os
    assert os.access(LINT, os.X_OK) and LINT.read_text().startswith("#!")
