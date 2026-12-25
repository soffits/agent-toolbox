#!/usr/bin/env python3
"""Send one tiny request per model (and per reasoning level) to a chat endpoint and print a compact
result table, headed by a line with the protocol and base URL, so a saved table keeps its route: model, effort,
HTTP status, reasoning tokens, input/output tokens, and the reply text or a sanitised error. The key is read from
an environment variable or a file, never from argv, and never printed: it is masked as <key> in a reply too.
A redirect is not followed (the auth header would go to another host); it is reported instead.
Requests carry a desktop-browser User-Agent because some gateways behind a bot filter reject urllib's default one;
nothing else about the client is disguised.

--base is the URL up to and including the version segment, with any provider prefix kept
(https://host/prefix/v1): openai posts to <base>/chat/completions with Bearer auth, anthropic posts to
<base>/messages with x-api-key and anthropic-version. --config prints the sha256 of the client's config file
before and after the probes, so the report shows testing changed nothing. A 200 with zero reasoning tokens
for a requested effort means the level was most likely accepted with thinking off. The exit status is 0 only
when every reply was a 200 whose body is a JSON object; a 200 that is not (an HTML page from a gateway) keeps
its row and note but counts as a failure. An empty or missing key file or a missing --config file stops with
exit 2 before any request.

Needs Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"redirect to {urllib.parse.urlsplit(newurl).netloc}; stopped",
                                     headers, fp)


def digest(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def request(args, key: str, model: str, effort: str | None) -> urllib.request.Request:
    if args.protocol == "openai":
        body = {"model": model, "max_tokens": args.max_tokens, "messages": [{"role": "user", "content": args.prompt}]}
        if effort:
            body["reasoning_effort"] = effort
        url, headers = args.base.rstrip("/") + "/chat/completions", {"Authorization": f"Bearer {key}"}
    else:
        body = {"model": model, "max_tokens": args.max_tokens, "messages": [{"role": "user", "content": args.prompt}]}
        url, headers = args.base.rstrip("/") + "/messages", {"x-api-key": key, "anthropic-version": "2023-06-01"}
    headers |= {"Content-Type": "application/json", "User-Agent": UA}
    return urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)


def summary(data: dict, protocol: str, key: str) -> tuple[str, str, str]:
    usage = data.get("usage") or {}
    if protocol == "openai":
        message = (data.get("choices") or [{}])[0].get("message") or {}
        text = message.get("content") or ""
        details = usage.get("completion_tokens_details") or {}
        reasoning = details.get("reasoning_tokens")
        if reasoning is None and message.get("reasoning_content"):
            reasoning = "yes"
        tokens = f"{usage.get('prompt_tokens', '?')}/{usage.get('completion_tokens', '?')}"
    else:
        text = "".join(part.get("text", "") for part in data.get("content") or [] if part.get("type") == "text")
        reasoning = "yes" if any(part.get("type") == "thinking" for part in data.get("content") or []) else None
        tokens = f"{usage.get('input_tokens', '?')}/{usage.get('output_tokens', '?')}"
    return text.replace(key, "<key>").strip().replace("\n", " ")[:60], "-" if reasoning is None else str(reasoning), tokens


def error_text(exc: urllib.error.HTTPError, key: str) -> str:
    raw = exc.read().decode("utf-8", "replace") if exc.fp else ""
    if not raw.strip():
        raw = str(exc.reason)
    title = re.search(r"<title>(.*?)</title>", raw, re.I | re.S)
    if title:
        raw = "html: " + title.group(1).strip()
    else:
        try:
            data = json.loads(raw)
            err = data.get("error") or data if isinstance(data, dict) else data
            raw = (err.get("message") or err.get("type") or raw) if isinstance(err, dict) else str(err)
        except ValueError:
            pass
    return " ".join(raw.replace(key, "<key>").split())[:100]


def probe(opener, args, key: str, model: str, effort: str | None) -> tuple[list[str], bool]:
    try:
        with opener.open(request(args, key, model, effort), timeout=args.timeout) as resp:
            status = str(resp.status)
            try:
                data = json.load(resp)
            except ValueError:
                return [model, effort or "-", status, "-", "-", "reply is not JSON"], False
            if not isinstance(data, dict):
                return [model, effort or "-", status, "-", "-", "reply is not a JSON object"], False
            try:
                text, reasoning, tokens = summary(data, args.protocol, key)
            except (AttributeError, TypeError, IndexError):
                return [model, effort or "-", status, "-", "-", "reply has an unexpected shape"], False
            return [model, effort or "-", status, reasoning, tokens, text], status == "200"
    except urllib.error.HTTPError as exc:
        return [model, effort or "-", str(exc.code), "-", "-", error_text(exc, key)], False
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return [model, effort or "-", "net", "-", "-", type(exc).__name__ + ": " + str(getattr(exc, "reason", exc))[:80]], False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="endpoint up to and including /v1 (provider prefix kept)")
    ap.add_argument("--protocol", choices=["openai", "anthropic"], required=True)
    ap.add_argument("--model", action="append", required=True, help="repeat for each model")
    key = ap.add_mutually_exclusive_group(required=True)
    key.add_argument("--key-env", help="environment variable holding the key")
    key.add_argument("--key-file", help="file whose first line is the key")
    ap.add_argument("--reasoning-effort", action="append", default=[], help="openai: repeat for each level to try")
    ap.add_argument("--config", help="client config file to fingerprint before and after")
    ap.add_argument("--prompt", default="Reply with exactly: ok")
    ap.add_argument("--max-tokens", type=int, default=16)
    ap.add_argument("--timeout", type=float, default=60)
    args = ap.parse_args(argv)
    if args.protocol == "anthropic" and args.reasoning_effort:
        ap.error("--reasoning-effort is sent only with --protocol openai")

    if args.key_env:
        secret = os.environ.get(args.key_env, "")
    else:
        try:
            lines = pathlib.Path(args.key_file).expanduser().read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            print(f"probe.py: cannot read the key file {args.key_file}: {type(exc).__name__}", file=sys.stderr)
            return 2
        secret = lines[0].strip() if lines else ""
    if not secret:
        print("probe.py: the key is empty", file=sys.stderr)
        return 2
    config = pathlib.Path(args.config).expanduser() if args.config else None
    if config and not config.is_file():
        print(f"probe.py: no config file at {config}", file=sys.stderr)
        return 2
    before = digest(config) if config else None
    if config:
        print(f"config sha256 before: {before}")
    opener = urllib.request.build_opener(NoRedirect)
    rows = [["model", "effort", "status", "reasoning", "in/out", "reply or error"]]
    ok = True
    for model in args.model:
        for effort in args.reasoning_effort or [None]:
            row, success = probe(opener, args, secret, model, effort)
            rows.append(row)
            ok = ok and success
    widths = [max(len(row[i]) for row in rows) for i in range(5)]
    print(f"protocol {args.protocol}, base {args.base.replace(secret, '<key>')}")
    for row in rows:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)) + "  " + row[5])
    if config:
        after = digest(config)
        print(f"config sha256 after:  {after} ({'unchanged' if after == before else 'CHANGED'})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
