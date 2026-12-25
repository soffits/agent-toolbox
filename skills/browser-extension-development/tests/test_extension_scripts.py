from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import zipfile

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
ENV = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def run(cmd, tmp_path, cwd=None):
    env = {**ENV, "HOME": str(tmp_path)}
    return subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)


SHELL_HELP = {
    "merge-when-green.sh": ["<pr>", "project-dir", "CHECK=", "Exit codes"],
    "release-prerelease.sh": ["<old>", "<new>", "<scratch-dir>", "## Unreleased"],
    "merge-chain.sh": ["<project-dir>", "<spec-file>", '"==="', '"---"', "PR body"],
}


@pytest.mark.parametrize("script", sorted(SHELL_HELP))
def test_release_scripts_print_usage(script, tmp_path):
    out = run(["bash", str(SCRIPTS / script), "--help"], tmp_path)
    assert out.returncode == 0 and out.stdout.startswith("usage:")
    for word in SHELL_HELP[script]:
        assert word in out.stdout, (script, word)
    missing = run(["bash", str(SCRIPTS / script)], tmp_path)
    assert missing.returncode == 2 and "usage:" in missing.stderr


def test_merge_chain_rejects_partial_release_arguments(tmp_path):
    out = run(["bash", str(SCRIPTS / "merge-chain.sh"), str(tmp_path), "spec", "0.1.0"], tmp_path)
    assert out.returncode == 2 and "usage:" in out.stderr


def test_resolve_changelog_keeps_both_sides(tmp_path):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("## Unreleased\n<<<<<<< HEAD\n- one\n=======\n- two\n>>>>>>> abc (feat)\n\n## 0.1.0\n")
    assert run([sys.executable, str(SCRIPTS / "resolve-changelog.py"), "--help"], tmp_path).returncode == 0
    assert run([sys.executable, str(SCRIPTS / "resolve-changelog.py"), str(changelog)], tmp_path).returncode == 0
    assert changelog.read_text() == "## Unreleased\n- one\n- two\n\n## 0.1.0\n"


def write_zip(path, files):
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return path


MANIFEST = {"name": "Demo", "version": "0.3.0", "version_name": "0.3.0 beta 2", "manifest_version": 3,
            "permissions": ["storage", "tabs"], "host_permissions": ["<all_urls>"]}


def verify(tmp_path, *args):
    return run([sys.executable, str(SCRIPTS / "verify-release-zip.py"), *map(str, args)], tmp_path)


def test_verify_release_zip_passes_a_clean_zip(tmp_path):
    good = write_zip(tmp_path / "good.zip", {"manifest.json": json.dumps(MANIFEST),
                                              "background.js": 'if (k.includes("sk-ant-oat")) {}'})
    out = verify(tmp_path, good, "--version", "0.3.0-beta.2")
    assert out.returncode == 0, out.stdout
    assert "version_name: 0.3.0 beta 2" in out.stdout and "manifest_version: 3" in out.stdout
    assert "--previous" in verify(tmp_path, "--help").stdout


def test_verify_release_zip_reports_what_must_not_ship(tmp_path):
    key = "sk-proj-" + "a1B2" * 12
    bad = write_zip(tmp_path / "bad.zip", {"chrome/manifest.json": json.dumps(MANIFEST), "app.js.map": "{}",
                                            ".env": "X=1", "app.js": f'const k="{key}";'})
    out = verify(tmp_path, bad)
    assert out.returncode == 1
    for text in ("not at the zip root", "source map: app.js.map", "env or secret file: .env", "OpenAI/Anthropic key in app.js"):
        assert text in out.stdout, text


def test_verify_release_zip_checks_the_version(tmp_path):
    final = write_zip(tmp_path / "final.zip", {"manifest.json": json.dumps(MANIFEST)})
    out = verify(tmp_path, final, "--version", "0.3.0")
    assert out.returncode == 1 and "final version still has version_name" in out.stdout
    out = verify(tmp_path, final, "--version", "0.4.0-beta.1")
    assert "expected '0.4.0'" in out.stdout and "expected '0.4.0 beta 1'" in out.stdout


def test_verify_release_zip_checks_the_manifest_version_only_when_asked(tmp_path):
    v3 = write_zip(tmp_path / "v3.zip", {"manifest.json": json.dumps(MANIFEST)})
    assert verify(tmp_path, v3, "--manifest-version", 3).returncode == 0
    assert verify(tmp_path, v3).returncode == 0
    out = verify(tmp_path, v3, "--manifest-version", 2)
    assert out.returncode == 1 and "manifest_version is 3, expected 2" in out.stdout
    v2 = write_zip(tmp_path / "v2.zip", {"manifest.json": json.dumps({**MANIFEST, "manifest_version": 2})})
    out = verify(tmp_path, v2, "--manifest-version", 3)
    assert out.returncode == 1 and "manifest_version is 2, expected 3" in out.stdout
    absent = write_zip(tmp_path / "absent.zip", {"manifest.json": json.dumps({"name": "Demo"})})
    out = verify(tmp_path, absent, "--manifest-version", 3)
    assert out.returncode == 1 and "manifest_version is None, expected 3" in out.stdout
    assert "--manifest-version" in verify(tmp_path, "--help").stdout


def test_verify_release_zip_skips_the_manifest_version_of_a_manifest_it_cannot_read(tmp_path):
    bad = write_zip(tmp_path / "bad.zip", {"manifest.json": "{not json"})
    out = verify(tmp_path, bad, "--manifest-version", 3)
    assert out.returncode == 1 and "manifest.json is not valid JSON" in out.stdout and "expected 3" not in out.stdout
    nested = write_zip(tmp_path / "nested.zip", {"chrome/manifest.json": json.dumps(MANIFEST)})
    out = verify(tmp_path, nested, "--manifest-version", 3)
    assert "not at the zip root" in out.stdout and "expected 3" not in out.stdout


def test_verify_release_zip_diffs_permissions(tmp_path):
    old = write_zip(tmp_path / "old.zip", {"manifest.json": json.dumps({**MANIFEST, "permissions": ["storage", "offscreen"]})})
    new = write_zip(tmp_path / "new.zip", {"manifest.json": json.dumps(MANIFEST)})
    out = verify(tmp_path, new, "--previous", old)
    assert "+ permissions: tabs" in out.stdout and "- permissions: offscreen" in out.stdout


@pytest.fixture
def clone(tmp_path):
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    git = lambda *a, cwd=work: subprocess.run(["git", *a], cwd=cwd, env={**ENV, "HOME": str(tmp_path)},
                                               check=True, capture_output=True)
    git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    git("clone", "-q", str(origin), str(work), cwd=tmp_path)
    (work / ".gitignore").write_text(".output/\n")
    (work / "package.json").write_text('{"name": "demo-ext"}\n')
    git("add", ".")
    git("commit", "-qm", "init")
    git("push", "-q", "-u", "origin", "HEAD:main")
    build = work / ".output/chrome-mv3"
    build.mkdir(parents=True)
    (build / "manifest.json").write_text(json.dumps(MANIFEST))
    (build / "icons").mkdir()
    (build / "icons/16.png").write_bytes(b"png")
    return work, git


def make_zip(tmp_path, work):
    return run([sys.executable, str(SCRIPTS / "make-test-zip.py"), str(work), "--out", str(tmp_path / "out")], tmp_path)


def test_make_test_zip_names_by_sha_and_reports(tmp_path, clone):
    work, git = clone
    out = make_zip(tmp_path, work)
    assert out.returncode == 0, out.stderr
    sha = subprocess.run(["git", "-C", str(work), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    target = tmp_path / "out" / f"demo-ext-chrome-mv3-{sha}.zip"
    assert target.is_file() and "entries: 2" in out.stdout and "sha256: " in out.stdout
    assert "version_name: 0.3.0 beta 2" in out.stdout
    assert sorted(zipfile.ZipFile(target).namelist()) == ["icons/16.png", "manifest.json"]


def test_make_test_zip_refuses_a_dirty_tree(tmp_path, clone):
    work, _ = clone
    (work / "package.json").write_text('{"name": "changed"}\n')
    out = make_zip(tmp_path, work)
    assert out.returncode == 1 and "uncommitted" in out.stderr


def test_make_test_zip_refuses_a_stale_build(tmp_path, clone):
    work, _ = clone
    old = time.time() - 3600
    os.utime(work / ".output/chrome-mv3/manifest.json", (old, old))
    out = make_zip(tmp_path, work)
    assert out.returncode == 1 and "older than the HEAD commit" in out.stderr


def test_make_test_zip_refuses_a_head_behind_upstream(tmp_path, clone):
    work, git = clone
    other = tmp_path / "other"
    git("clone", "-q", str(tmp_path / "origin.git"), str(other), cwd=tmp_path)
    git("commit", "-q", "--allow-empty", "-m", "later", cwd=other)
    git("push", "-q", "origin", "HEAD:main", cwd=other)
    out = make_zip(tmp_path, work)
    assert out.returncode == 1 and "behind origin/main" in out.stderr


def node_strips_types():
    node = shutil.which("node")
    probe = node and subprocess.run([node, "-e", "process.exit(process.features.typescript ? 0 : 1)"], capture_output=True)
    return bool(probe) and probe.returncode == 0


@pytest.mark.skipif(not node_strips_types(), reason="needs a Node that runs .mts files")
def test_locale_audit_checks_messages_json_and_long_strings(tmp_path):
    (tmp_path / "i18n.mjs").write_text(
        'const m = {"en-US": {a: "Hi {name}", b: {c: "x".repeat(120)}}, "de-DE": {a: "Hallo {name}", b: {c: "y"}}};\n'
        "export const getMessages = (code) => m[code];\n")
    for locale, text in (("en", '{"x": {"message": "y"}}'), ("de", '{"x":')):
        (tmp_path / "public/_locales" / locale).mkdir(parents=True)
        (tmp_path / "public/_locales" / locale / "messages.json").write_text(text)
    env = {**ENV, "HOME": str(tmp_path), "I18N_MODULE": "i18n.mjs", "LOCALES": "en-US,de-DE"}
    script = str(SCRIPTS / "locale-audit.mts")
    help_out = subprocess.run(["node", script, "--help"], capture_output=True, text=True, env=env, cwd=tmp_path)
    assert help_out.returncode == 0 and "I18N_MODULE" in help_out.stdout and "MESSAGES_DIR" in help_out.stdout
    out = subprocess.run(["node", script], capture_output=True, text=True, env=env, cwd=tmp_path)
    assert out.returncode == 1, out.stderr
    assert "invalid" in out.stdout and "de/messages.json" in out.stdout
    assert "en-US strings over 100 characters: 1" in out.stdout and "problems 1" in out.stdout


def test_verify_release_zip_masks_the_keys_it_reports(tmp_path):
    first, second = "sk-proj-" + "a1B2" * 12, "sk-proj-" + "c3D4" * 12
    bad = write_zip(tmp_path / "keys.zip", {"manifest.json": json.dumps(MANIFEST),
                                             "app.js": f'const a="{first}", b="{second}";'})
    out = verify(tmp_path, bad)
    assert out.returncode == 1
    assert first not in out.stdout and second not in out.stdout
    assert first[12:] not in out.stdout and second[12:] not in out.stdout
    assert "OpenAI/Anthropic key in app.js at 9" in out.stdout
    assert f"({len(first)} chars)" in out.stdout and "const a=" in out.stdout
    assert "masked" in verify(tmp_path, "--help").stdout


def test_verify_release_zip_masks_a_private_key_body(tmp_path):
    body = "MIIE" + "pAIBAAKCAQEA" * 8
    pem = "-----BEGIN RSA " + "PRIVATE KEY-----\n" + body + "\n-----END RSA " + "PRIVATE KEY-----"
    bad = write_zip(tmp_path / "pem.zip", {"manifest.json": json.dumps(MANIFEST), "k.txt": pem})
    out = verify(tmp_path, bad)
    assert out.returncode == 1 and "private key in k.txt at 0" in out.stdout
    assert body[:20] not in out.stdout


def test_verify_release_zip_checks_the_version_of_an_empty_manifest(tmp_path):
    empty = write_zip(tmp_path / "empty.zip", {"manifest.json": "{}"})
    out = verify(tmp_path, empty, "--version", "0.2.0")
    assert out.returncode == 1 and "expected '0.2.0'" in out.stdout


@pytest.mark.parametrize("text, problem", [("{not json", "not valid JSON"), ("[1, 2]", "not a JSON object")])
def test_verify_release_zip_reports_a_malformed_manifest(tmp_path, text, problem):
    bad = write_zip(tmp_path / "bad.zip", {"manifest.json": text, "app.js.map": "{}"})
    out = verify(tmp_path, bad, "--version", "0.2.0")
    assert out.returncode == 1 and "Traceback" not in out.stderr, out.stderr
    assert f"manifest.json is {problem}" in out.stdout and "expected '0.2.0'" not in out.stdout and "source map: app.js.map" in out.stdout
    good = write_zip(tmp_path / "good.zip", {"manifest.json": json.dumps(MANIFEST)})
    out = verify(tmp_path, good, "--previous", bad)
    assert out.returncode == 1 and "Traceback" not in out.stderr, out.stderr
    assert f"manifest.json in {bad} is {problem}" in out.stdout


def test_verify_release_zip_accepts_the_final_release_script_output(tmp_path):
    final = write_zip(tmp_path / "final.zip", {"manifest.json": json.dumps({**MANIFEST, "version_name": "0.3.0"})})
    out = verify(tmp_path, final, "--version", "0.3.0")
    assert out.returncode == 0, out.stdout
    dropped = write_zip(tmp_path / "dropped.zip", {"manifest.json": json.dumps({k: v for k, v in MANIFEST.items() if k != "version_name"})})
    assert verify(tmp_path, dropped, "--version", "0.3.0").returncode == 0
    beta = write_zip(tmp_path / "beta.zip", {"manifest.json": json.dumps(MANIFEST)})
    out = verify(tmp_path, beta, "--version", "0.3.0")
    assert out.returncode == 1 and "version_name '0.3.0 beta 2'" in out.stdout


def test_make_test_zip_can_run_twice_from_the_clone(tmp_path, clone):
    work, _ = clone
    for _ in range(2):
        out = run([sys.executable, str(SCRIPTS / "make-test-zip.py"), "."], tmp_path, cwd=work)
        assert out.returncode == 0, out.stderr
    assert len(list((work / ".output").glob("demo-ext-chrome-mv3-*.zip"))) == 1
    assert "build folder's parent" in run([sys.executable, str(SCRIPTS / "make-test-zip.py"), "--help"], tmp_path).stdout


FAKE_GH = r'''#!/usr/bin/env python3
import os, subprocess, sys
home = os.environ["HOME"]
state = os.path.join(home, "gh-state")
os.makedirs(state, exist_ok=True)
a = sys.argv[1:]
def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
if a[:2] == ["pr", "create"]:
    print("https://example.invalid/pull/7")
elif a[:2] == ["pr", "list"]:
    print("7")
elif a[:2] == ["pr", "checks"]:
    print("lint\tpass\t1s\thttps://example.invalid/run/1")
elif a[:2] == ["pr", "merge"]:
    open(os.path.join(state, "merge-args"), "a").write(" ".join(a) + "\n")
    merger = os.path.join(home, "merger")
    git("clone", "-q", os.path.join(home, "origin.git"), merger)
    git("merge", "--squash", "origin/chore/release-0.2.0", cwd=merger)
    git("commit", "-qm", "chore(release): 0.2.0 (#7)", cwd=merger)
    git("push", "-q", "origin", "HEAD:main", cwd=merger)
    open(os.path.join(state, "merge"), "w").write(git("rev-parse", "HEAD", cwd=merger))
    git("commit", "-q", "--allow-empty", "-m", "concurrent merge", cwd=merger)
    git("push", "-q", "origin", "HEAD:main", cwd=merger)
elif a[:2] == ["pr", "view"] and "mergeCommit" in a:
    print(open(os.path.join(state, "merge")).read() if os.path.exists(os.path.join(state, "merge")) else open(os.path.join(state, "head")).read())
elif a[:2] == ["pr", "view"] and "headRefOid" in a:
    print("0123456789abcdef0123456789abcdef01234567")
elif a[:2] == ["pr", "view"]:
    print("MERGED")
elif a[:2] == ["run", "list"]:
    print("completed success")
else:
    sys.exit("fake gh: unexpected " + " ".join(a))
'''


def install_fakes(tmp_path, with_npm=False):
    bindir = tmp_path / ".local/bin"
    bindir.mkdir(parents=True, exist_ok=True)
    for name, text in (("gh", FAKE_GH), ("sleep", "#!/bin/sh\nexit 0\n"),
                       ("npm", "#!/bin/sh\nsed -i \"s/\\\"version\\\": \\\"[^\\\"]*\\\"/\\\"version\\\": \\\"$2\\\"/\" package.json\n")):
        if name == "npm" and not with_npm:
            continue
        (bindir / name).write_text(text)
        (bindir / name).chmod(0o755)


def test_release_scripts_are_executable_with_shebangs():
    for script in SCRIPTS.glob("*"):
        if script.suffix in (".sh", ".py"):
            assert os.access(script, os.X_OK), script.name
            assert script.read_text().startswith("#!"), script.name


def test_merge_when_green_keeps_a_worktree_with_unsaved_work(tmp_path, clone):
    work, git = clone
    install_fakes(tmp_path)
    head = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (tmp_path / "gh-state").mkdir()
    (tmp_path / "gh-state/head").write_text(head)
    side = tmp_path / "side"
    git("worktree", "add", "-q", str(side), "-b", "feat")
    (side / "notes.txt").write_text("unsaved")
    script = str(SCRIPTS / "merge-when-green.sh")
    out = run(["bash", script, "7", str(work), str(side), "feat"], tmp_path)
    assert out.returncode == 0, out.stdout + out.stderr
    assert "--match-head-commit 0123456789abcdef0123456789abcdef01234567" in (tmp_path / "gh-state/merge-args").read_text()
    assert "kept" in out.stderr and (side / "notes.txt").read_text() == "unsaved"
    assert "feat" in subprocess.run(["git", "-C", str(work), "branch"], capture_output=True, text=True).stdout
    (side / "notes.txt").unlink()
    out = run(["bash", script, "7", str(work), str(side), "feat"], tmp_path)
    assert out.returncode == 0, out.stdout + out.stderr
    assert not side.exists()
    assert "feat" not in subprocess.run(["git", "-C", str(work), "branch"], capture_output=True, text=True).stdout


def test_release_prerelease_rejects_an_empty_scratch_dir(tmp_path, clone):
    work, _ = clone
    install_fakes(tmp_path, with_npm=True)
    out = run(["bash", str(SCRIPTS / "release-prerelease.sh"), "0.1.0", "0.2.0", "", str(work)], tmp_path)
    assert out.returncode != 0 and "scratch-dir must not be empty" in out.stderr
    branches = subprocess.run(["git", "-C", str(work), "branch", "--list", "chore/release-*"], capture_output=True, text=True).stdout
    assert branches.strip() == ""


def test_release_prerelease_tags_the_bump_prs_merge_commit(tmp_path, clone):
    work, git = clone
    install_fakes(tmp_path, with_npm=True)
    (work / "package.json").write_text('{"name": "demo-ext", "version": "0.1.0"}\n')
    (work / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n\n- a change\n")
    git("add", ".")
    git("commit", "-qm", "versioned")
    git("push", "-q", "origin", "HEAD:main")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    out = run(["bash", str(SCRIPTS / "release-prerelease.sh"), "0.1.0", "0.2.0", str(scratch), str(work)], tmp_path)
    assert out.returncode == 0, out.stdout + out.stderr
    merge = (tmp_path / "gh-state/merge").read_text().strip()
    origin_head = subprocess.run(["git", "-C", str(tmp_path / "origin.git"), "rev-parse", "main"], capture_output=True, text=True).stdout.strip()
    tagged = subprocess.run(["git", "-C", str(tmp_path / "origin.git"), "rev-parse", "v0.2.0^{commit}"], capture_output=True, text=True).stdout.strip()
    assert tagged == merge != origin_head
    assert f"tagged v0.2.0 at {merge}" in out.stdout
    assert not (scratch / "release-0.2.0").exists()
