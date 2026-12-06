#!/usr/bin/env python3
"""Reword a finished text with a second model so it no longer carries
Claude's statistical text watermark (token-choice pattern, SynthID-Text style).

The second model rewrites word choice and some phrasing while keeping meaning,
facts, names, numbers, links, code and formatting. Output goes to stdout (or -o).
A short change report goes to stderr so the caller can check how much moved: `changed` (share of tokens
moved), `kept_4grams` (share of the source's 4-token runs still present; a warning above 0.3 means run it
again on its own output) and `missing_protected` (URLs, emails, numbers, inline code that didn't survive;
any of them makes the exit status 3, so put them back before using the text).

Usage:
  naturalize.py input.md [-o out.md] [--provider NAME] [--strength light|medium] [--temperature T]
  cat text | naturalize.py - > out.md

Providers (OpenAI-compatible chat endpoints) are tried in order; one whose key is missing or
whose call fails is skipped. They come from `providers` in the `[naturalize]` table of the toolbox config file
($AGENT_TOOLBOX_CONFIG, else ~/.config/agent-toolbox/config.toml; a list of {name, base_url, key_env, env_file,
model}); the key is the variable key_env, from the environment or from env_file (a KEY=value file; `~` allowed,
relative to the config file's folder). Needs Python 3.11+. NATURALIZE_BASE_URL (+ NATURALIZE_KEY_ENV, NATURALIZE_ENV_FILE, NATURALIZE_MODEL)
puts one more provider first; the model must be neither Claude nor Gemini, whose rewording stamps a fresh mark;
a provider whose model id contains "claude" or "gemini" is refused.
Requests carry a desktop browser User-Agent because some API gateways block Python urllib's default one.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import pathlib
import re
import sys
import tomllib
import urllib.request

def toolbox_settings(table: str) -> tuple[dict, pathlib.Path]:
    path = pathlib.Path(os.environ.get("AGENT_TOOLBOX_CONFIG") or "~/.config/agent-toolbox/config.toml").expanduser()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    return data.get(table) or {}, path.parent


def load_env_file(path: pathlib.Path) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        lines = path.expanduser().read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.removeprefix("export ").split("=", 1)
            values[key.strip()] = value.strip().strip("'\"")
    return values


CONFIG, BASE_DIR = toolbox_settings("naturalize")
PROVIDERS = [(provider["name"], provider["base_url"], provider["key_env"], provider.get("env_file", ""),
              provider["model"]) for provider in CONFIG.get("providers") or []]
if os.environ.get("NATURALIZE_BASE_URL"):
    PROVIDERS.insert(0, ("custom", os.environ["NATURALIZE_BASE_URL"],
                         os.environ.get("NATURALIZE_KEY_ENV", "NATURALIZE_API_KEY"),
                         os.environ.get("NATURALIZE_ENV_FILE", ""),
                         os.environ.get("NATURALIZE_MODEL") or (PROVIDERS[0][4] if PROVIDERS else "")))
MAX_KEPT_4GRAMS = 0.3
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36"

STRENGTH = {
    "light": "Swap words for natural synonyms and vary connectives; keep sentence shapes.",
    "medium": "Recast every sentence with a different grammatical structure and word order, "
    "not just swapped words. Never copy 4 or more consecutive words from the source "
    "except the protected items below.",
}

PROMPT = """You are rewording a finished text written by someone else. Goal: the same text, \
said with different word choices, so it reads as naturally as the original.

{strength}

Keep exactly: the meaning, every fact, names, numbers, dates, amounts, URLs, email addresses, \
quoted material, code blocks and inline code, Markdown structure, line breaks, list layout, \
the language (do not translate), tone and register, and roughly the same length.
Restructuring must never make the text more formal or more stiff. Write the way a fluent \
native speaker would say it to a colleague: plain everyday words, active voice, the same \
person (keep "I" and "you"), contractions where the source has them, short sentences where \
the source is short. Do not reach for words like additionally, furthermore, therefore, \
thus, consequently, thereby, utilize, commence, prior to, in order to, merely, ought, \
"capable of", "in ... fashion", or rare verbs used only to avoid repeating a word.
Do not add or remove content, do not fix or comment on anything, do not add a preface.
Output only the reworded text."""


def call_model(text: str, strength: str, temperature: float, only: str | None) -> tuple[str, str]:
    errors = []
    for name, base, key_env, env_file, model in PROVIDERS:
        if only and name != only:
            continue
        if re.search(r"claude|gemini", model, re.I):
            errors.append(f"{name}: model {model} would stamp its own mark")
            continue
        key = os.environ.get(key_env) or (
            load_env_file(BASE_DIR / pathlib.Path(env_file).expanduser()).get(key_env) if env_file else None)
        if not key:
            errors.append(f"{name}: no {key_env}")
            continue
        try:
            return call_one(base, key, model, text, strength, temperature), f"{name}:{model}"
        except Exception as exc:
            errors.append(f"{name}: {exc}")
            print(f"{name} failed, trying next: {exc}", file=sys.stderr)
    sys.exit("all providers failed: " + "; ".join(errors))


def call_one(base: str, key: str, model: str, text: str, strength: str, temperature: float) -> str:
    body = {
        "model": model,
        "temperature": temperature,
        "top_p": 0.95,
        "messages": [
            {"role": "system", "content": PROMPT.format(strength=STRENGTH[strength])},
            {"role": "user", "content": text},
        ],
    }
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.load(resp)
    out = data["choices"][0]["message"]["content"] or ""
    out = re.sub(r"(?s)^\s*<think>.*?</think>\s*", "", out)
    return out.strip("\n") + "\n"


def tokens(s: str) -> list[str]:
    return re.findall(r"[\u3400-\u9fff]|[A-Za-z0-9_']+|\S", s)


def ngram_overlap(a: list[str], b: list[str], n: int = 4) -> float:
    src = {tuple(a[i:i + n]) for i in range(len(a) - n + 1)}
    out = {tuple(b[i:i + n]) for i in range(len(b) - n + 1)}
    return len(src & out) / len(src) if src else 0.0


def protected(s: str) -> set[str]:
    pats = [r"https?://\S+", r"[\w.+-]+@[\w-]+\.[\w.]+", r"`[^`\n]+`", r"\d[\d,.:/-]*\d|\d"]
    return {m.rstrip(".,;:!?)") for p in pats for m in re.findall(p, s)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="file path, or - for stdin")
    ap.add_argument("-o", "--output")
    ap.add_argument("--provider", choices=[p[0] for p in PROVIDERS], help="use only this provider")
    ap.add_argument("--strength", choices=STRENGTH, default="medium")
    ap.add_argument("--temperature", type=float, default=0.9)
    args = ap.parse_args()

    src = sys.stdin.read() if args.input == "-" else pathlib.Path(args.input).read_text(encoding="utf-8")
    out, used = call_model(src, args.strength, args.temperature, args.provider)

    if args.output:
        pathlib.Path(args.output).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)

    a, b = tokens(src), tokens(out)
    changed = 1 - difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    missing = sorted(protected(src) - protected(out))
    report = {
        "model": used,
        "tokens_in": len(a),
        "tokens_out": len(b),
        "changed": round(changed, 2),
        "kept_4grams": round(ngram_overlap(a, b), 2),
        "missing_protected": missing,
    }
    print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
    if report["kept_4grams"] > MAX_KEPT_4GRAMS:
        print(f"warning: kept_4grams above {MAX_KEPT_4GRAMS}; run naturalize.py again on its own output",
              file=sys.stderr)
    if missing:
        print("error: the rewrite lost protected items; put them back before using it: " + ", ".join(missing),
              file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
