#!/usr/bin/env python3
"""Zip a fresh extension build for a tester, named by the commit it was built from.

Usage:
  python3 make-test-zip.py CLONE [--build-dir .output/chrome-mv3] [--name NAME] [--out DIR] [--no-fetch]

Build first (WXT: `npm run build:chrome`). The script then:
  - runs `git fetch` in CLONE (skip with --no-fetch) and refuses when the tree has
    uncommitted or untracked files, when HEAD is behind its upstream branch, or when
    the build's manifest.json is older than the HEAD commit (rebuild);
  - zips the contents of the build folder so manifest.json sits at the zip root, as
    DIR/<name>-<build folder>-<short sha>.zip (NAME defaults to package.json's name,
    DIR to the build folder's parent, e.g. .output/, which the project already
    ignores, so the zip never dirties the tree for the next run);
  - reads the zip back and prints its path, entry count, the manifest's name,
    version, version_name and manifest_version, size and SHA256.
It also prints how far HEAD is from origin/main, so a fix branch built on an old
main is visible. Exits 0 on success, 1 when it refuses, 2 on bad arguments.
Standard library and git only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import zipfile


def git(clone: pathlib.Path, *args: str, check: bool = True) -> str:
    out = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, text=True)
    if check and out.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout.strip() if out.returncode == 0 else ""


def refuse(message: str) -> int:
    print(f"refused: {message}", file=sys.stderr)
    return 1


def zip_name(clone: pathlib.Path, build: pathlib.Path, manifest: dict, name: str | None, sha: str) -> str:
    if not name:
        package = clone / "package.json"
        if package.is_file():
            name = json.loads(package.read_text(encoding="utf-8")).get("name")
    if not name:
        name = str(manifest.get("name", "extension"))
    return f"{name.replace('/', '-').lstrip('@')}-{build.name}-{sha}.zip"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clone", type=pathlib.Path, help="the project's git checkout")
    parser.add_argument("--build-dir", default=".output/chrome-mv3", help="build folder inside CLONE")
    parser.add_argument("--name", help="file name prefix (default: package.json name)")
    parser.add_argument("--out", type=pathlib.Path, help="folder for the zip (default: the build folder's parent)")
    parser.add_argument("--no-fetch", action="store_true", help="don't run git fetch first")
    args = parser.parse_args(argv)
    clone = args.clone.expanduser().resolve()
    build = clone / args.build_dir
    if not (clone / ".git").exists():
        parser.error(f"{clone} is not a git checkout")

    if not args.no_fetch:
        git(clone, "fetch", "-q")
    dirty = git(clone, "status", "--porcelain")
    if dirty:
        return refuse("uncommitted or untracked files; commit them or build from a clean tree:\n" + dirty)
    upstream = git(clone, "rev-parse", "--abbrev-ref", "@{upstream}", check=False)
    if upstream:
        behind = int(git(clone, "rev-list", "--count", "HEAD..@{upstream}"))
        if behind:
            return refuse(f"HEAD is {behind} commit(s) behind {upstream}; pull and rebuild")
    manifest_path = build / "manifest.json"
    if not manifest_path.is_file():
        return refuse(f"no manifest.json in {build}; build first")
    head_time = int(git(clone, "log", "-1", "--format=%ct", "HEAD"))
    if manifest_path.stat().st_mtime < head_time:
        return refuse(f"{manifest_path} is older than the HEAD commit; rebuild")

    sha = git(clone, "rev-parse", "--short", "HEAD")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir = args.out if args.out is not None else build.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    target = (out_dir / zip_name(clone, build, manifest, args.name, sha)).resolve()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(p for p in build.rglob("*") if p.is_file()):
            zf.write(path, path.relative_to(build).as_posix())

    with zipfile.ZipFile(target) as zf:
        entries = zf.namelist()
        packed = json.loads(zf.read("manifest.json"))
    print(f"zip: {target}")
    print(f"commit: {sha} ({git(clone, 'rev-parse', '--abbrev-ref', 'HEAD')})")
    base = git(clone, "rev-list", "--left-right", "--count", "HEAD...origin/main", check=False)
    if base:
        ahead, behind = base.split()
        print(f"against origin/main: {ahead} ahead, {behind} behind")
    print(f"entries: {len(entries)}")
    for key in ("name", "version", "version_name", "manifest_version"):
        print(f"{key}: {packed.get(key, '-')}")
    print(f"bytes: {target.stat().st_size}")
    print(f"sha256: {hashlib.sha256(target.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
