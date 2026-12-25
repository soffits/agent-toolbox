#!/usr/bin/env python3
"""Check a release zip of a browser extension before it is handed over or uploaded.

Usage:
  python3 verify-release-zip.py ZIP [--version X.Y.Z[-beta.N]] [--manifest-version N] [--previous OLD.zip]

Prints the manifest's name, version, version_name and manifest_version, then every
problem found:
  - manifest.json not at the zip root, not valid JSON, or not a JSON object;
  - with --version: the manifest `version` differs from X.Y.Z; for a pre-release
    (X.Y.Z-beta.N) `version_name` must be "X.Y.Z beta N"; a final version has no
    `version_name` or one equal to X.Y.Z (what release-prerelease.sh writes);
  - with --manifest-version: the manifest `manifest_version` differs from N (a Chrome zip
    takes 3);
  - source maps (*.map) and env or secret files (.env*, *.pem, *.key, *.p8, *.p12,
    *.pfx, *.jks, *.keystore, .npmrc, id_rsa and friends);
  - strings shaped like real keys (OpenAI/Anthropic sk-, AWS AKIA, GitHub ghp_ and
    github_pat_, Google AIza, Slack xox, Stripe sk_live_, PEM private keys), each
    with the text around it; the key itself is masked to its first characters and
    its length, so a real key is never printed. Bundled SDKs carry key-prefix checks such as
    includes("sk-ant-oat"); those are too short to match, but read each hit's
    context before calling it a leak.
With --previous (the zip the store last saw) it also prints permissions,
optional_permissions, host_permissions and optional_host_permissions added (+)
or removed (-); each added one needs its justification on the store's privacy tab.
Exits 0 when nothing is wrong, 1 on any problem, 2 when a zip can't be read.
Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import pathlib
import re
import sys
import zipfile

SECRET_FILES = (".env", ".env.*", "*.pem", "*.key", "*.p8", "*.p12", "*.pfx", "*.jks", "*.keystore", ".npmrc",
                "id_rsa*", "id_ecdsa*", "id_ed25519*")
KEY_PATTERNS = {
    "OpenAI/Anthropic key": r"\bsk-(?:proj-|ant-[a-z0-9]+-)?[A-Za-z0-9_-]{32,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}",
    "Slack token": r"\bxox[abposr]-[A-Za-z0-9-]{10,}",
    "Stripe live key": r"\b[sr]k_live_[0-9A-Za-z]{20,}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
}
TEXT_SUFFIXES = {".js", ".mjs", ".cjs", ".json", ".html", ".htm", ".css", ".txt", ".md", ".map", ".svg", ".xml", ".ts"}
PERMISSION_KEYS = ("permissions", "optional_permissions", "host_permissions", "optional_host_permissions")


def read_manifest(zf: zipfile.ZipFile) -> tuple[dict | None, str | None]:
    try:
        raw = zf.read("manifest.json")
    except KeyError:
        return None, None
    try:
        data = json.loads(raw)
    except ValueError:
        return {}, "not valid JSON"
    if not isinstance(data, dict):
        return {}, "not a JSON object"
    return data, None


def version_problems(manifest: dict, expected: str) -> list[str]:
    base, _, suffix = expected.partition("-")
    found = []
    if manifest.get("version") != base:
        found.append(f"manifest version is {manifest.get('version')!r}, expected {base!r}")
    name = manifest.get("version_name")
    if suffix:
        m = re.fullmatch(r"([a-z]+)\.(\d+)", suffix)
        wanted = f"{base} {m.group(1)} {m.group(2)}" if m else None
        if wanted and name != wanted:
            found.append(f"version_name is {name!r}, expected {wanted!r}")
    elif name is not None and name != base:
        found.append(f"final version still has version_name {name!r}")
    return found


def manifest_version_problems(manifest: dict, expected: int) -> list[str]:
    found = manifest.get("manifest_version")
    return [] if found == expected else [f"manifest_version is {found!r}, expected {expected}"]


def file_problems(names: list[str]) -> list[str]:
    found = []
    for name in names:
        base = name.rsplit("/", 1)[-1]
        if base.endswith(".map"):
            found.append(f"source map: {name}")
        elif any(fnmatch.fnmatch(base, pattern) for pattern in SECRET_FILES):
            found.append(f"env or secret file: {name}")
    return found


def key_hits(zf: zipfile.ZipFile, names: list[str]) -> list[str]:
    found = []
    compiled = {label: re.compile(pattern) for label, pattern in KEY_PATTERNS.items()}
    for name in names:
        if pathlib.PurePosixPath(name).suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = zf.read(name).decode("utf-8", errors="replace")
        hits = [(m.start(), m.end(), label) for label, pattern in compiled.items() for m in pattern.finditer(text)]
        spans = merge_spans(sorted((start, end) for start, end, _ in hits))
        for start, end, label in sorted(hits):
            context = masked(text, spans, max(0, start - 60), end + 60).replace("\n", " ")
            found.append(f"{label} in {name} at {start}: ...{context}...")
    return found


def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def mask(secret: str) -> str:
    return f"{secret[:6]}\u2026({len(secret)} chars)"


def masked(text: str, spans: list[tuple[int, int]], lo: int, hi: int) -> str:
    out, pos = [], lo
    for start, end in spans:
        if end <= lo or start >= hi:
            continue
        out.append(text[pos:max(pos, start)])
        out.append(mask(text[start:end]))
        pos = max(pos, end)
    out.append(text[pos:hi])
    return "".join(out)


def permission_diff(new: dict, old: dict) -> list[str]:
    lines = []
    for key in PERMISSION_KEYS:
        before, after = set(old.get(key, [])), set(new.get(key, []))
        lines += [f"+ {key}: {p}" for p in sorted(after - before)]
        lines += [f"- {key}: {p}" for p in sorted(before - after)]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("zip", type=pathlib.Path)
    parser.add_argument("--version", help="the release version, e.g. 0.3.0 or 0.3.0-beta.2")
    parser.add_argument("--manifest-version", type=int, help="the manifest format the store takes, e.g. 3 for Chrome")
    parser.add_argument("--previous", type=pathlib.Path, help="the zip the store last saw, for a permission diff")
    args = parser.parse_args(argv)
    try:
        zf = zipfile.ZipFile(args.zip)
        old, old_problem = None, None
        if args.previous:
            with zipfile.ZipFile(args.previous) as previous:
                old, old_problem = read_manifest(previous)
                old = old or {}
    except (OSError, zipfile.BadZipFile) as exc:
        print(f"cannot read zip: {exc}", file=sys.stderr)
        return 2

    with zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        manifest, manifest_problem = read_manifest(zf)
        problems = []
        if manifest_problem:
            problems.append(f"manifest.json is {manifest_problem}")
        if old_problem:
            problems.append(f"manifest.json in {args.previous} is {old_problem}")
        missing = manifest is None
        if missing:
            nested = [n for n in names if n.endswith("/manifest.json")]
            problems.append("manifest.json is not at the zip root" + (f" (found {nested[0]})" if nested else ""))
            manifest = {}
        print(f"zip: {args.zip} ({len(names)} files)")
        for key in ("name", "version", "version_name", "manifest_version"):
            print(f"{key}: {manifest.get(key, '-')}")
        if args.version and not missing and not manifest_problem:
            problems += version_problems(manifest, args.version)
        if args.manifest_version is not None and not missing and not manifest_problem:
            problems += manifest_version_problems(manifest, args.manifest_version)
        problems += file_problems(names)
        problems += key_hits(zf, names)

    if old is not None:
        diff = permission_diff(manifest, old)
        print("permission changes since the previous zip:" if diff else "permissions unchanged since the previous zip")
        for line in diff:
            print(f"  {line}")
    for problem in problems:
        print(f"PROBLEM: {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
