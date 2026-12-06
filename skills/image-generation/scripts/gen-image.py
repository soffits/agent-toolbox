#!/usr/bin/env python3
"""Generate or edit images through an OpenAI-compatible images endpoint (the default provider is `[image]` in the toolbox config).

Requests carry a desktop browser User-Agent because some API gateways block Python urllib's default one.

Usage:
  python3 gen-image.py --prompt-file p.txt --out out.png [--model gpt-image-1]
                       [--size 1536x1024] [--quality high] [--ref ref1.png --ref ref2.png]

With --ref, calls /images/edits so the references steer the result (characters, style).
Endpoint: $IMAGE_API_BASE, else setting `api_base`. Key: the variable named by $IMAGE_API_KEY_ENV, else
setting `api_key_env`, else IMAGE_API_KEY, taken from the environment or from the env file $IMAGE_ENV_FILE,
else setting `env_file` (`~` allowed; relative to the config file's folder), which this script reads itself, so
an agent can run it without seeing any key. Model: --model, else setting `model`.
Settings are the `[image]` table (api_base, api_key_env, env_file, model) of the toolbox config file:
$AGENT_TOOLBOX_CONFIG, else ~/.config/agent-toolbox/config.toml. Needs Python 3.11+.
"""
import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import tomllib
import urllib.error
import urllib.request
import uuid
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def toolbox_settings(table: str) -> tuple[dict, Path]:
    path = Path(os.environ.get("AGENT_TOOLBOX_CONFIG") or "~/.config/agent-toolbox/config.toml").expanduser()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    return data.get(table) or {}, path.parent


def load_env_file(path: Path) -> dict[str, str]:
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


def post(url, body, headers):
    req = urllib.request.Request(url, data=body, headers={**headers, "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code}: {e.read()[:600].decode(errors='replace')}")


def multipart(fields, files):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, path in files:
        name = os.path.basename(path)
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        with open(path, "rb") as f:
            data = f.read()
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\nContent-Type: {ctype}\r\n\r\n'.encode()
            + data
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=None)
    ap.add_argument("--size", default="1536x1024")
    ap.add_argument("--quality", default="high")
    ap.add_argument("--ref", action="append", default=[])
    a = ap.parse_args()

    conf, base_dir = toolbox_settings("image")
    env_file = os.environ.get("IMAGE_ENV_FILE") or conf.get("env_file")
    if env_file:
        for k, v in load_env_file(base_dir / Path(env_file).expanduser()).items():
            os.environ.setdefault(k, v)
    base = (os.environ.get("IMAGE_API_BASE") or conf.get("api_base") or "").rstrip("/")
    key = os.environ.get(os.environ.get("IMAGE_API_KEY_ENV") or conf.get("api_key_env") or "IMAGE_API_KEY", "")
    with open(a.prompt_file, encoding="utf-8") as f:
        prompt = f.read().strip()

    a.model = a.model or conf.get("model") or "gpt-image-1"
    t0 = time.time()
    if not (base and key):
        raise SystemExit("image endpoint or key not configured (IMAGE_API_BASE / IMAGE_API_KEY_ENV / IMAGE_ENV_FILE, "
                         "or the [image] settings api_base / api_key_env / env_file)")
    auth = {"Authorization": f"Bearer {key}"}
    if a.ref:
        body, ctype = multipart(
            {"model": a.model, "prompt": prompt, "size": a.size, "quality": a.quality, "n": "1"},
            [("image[]", p) for p in a.ref],
        )
        r = post(f"{base}/images/edits", body, {**auth, "Content-Type": ctype})
    else:
        body = json.dumps({"model": a.model, "prompt": prompt, "size": a.size, "quality": a.quality, "n": 1}).encode()
        r = post(f"{base}/images/generations", body, {**auth, "Content-Type": "application/json"})

    item = r["data"][0]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if item.get("b64_json"):
        with open(a.out, "wb") as f:
            f.write(base64.b64decode(item["b64_json"]))
    else:
        req = urllib.request.Request(item["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=300) as resp, open(a.out, "wb") as f:
            f.write(resp.read())
    with open(a.out, "rb") as f:
        head = f.read(4)
    ext = {b"\xff\xd8\xff": ".jpg", b"\x89PNG": ".png", b"RIFF": ".webp"}.get(head[:3] if head[:1] == b"\xff" else head, None)
    if ext and Path(a.out).suffix.lower() != ext:
        new = str(Path(a.out).with_suffix(ext))
        os.replace(a.out, new)
        a.out = new
    print(json.dumps({"out": a.out, "model": a.model, "seconds": round(time.time() - t0, 1), "usage": r.get("usage")}))


if __name__ == "__main__":
    main()
