#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in -h|--help)
  cat <<'EOF'
usage: chrome_for_testing_install.sh [VERSION|stable]

Download Chrome for Testing (linux64), check the storage md5, the zip and the
shared libraries, unpack it under $CFT_BASE/<version>, then point the `current`
link at it and remove old versions that are not running.

Environment:
  CFT_BASE  install root (default ~/.local/opt/chrome-for-testing)
  TMPDIR    where the download is unpacked (default /tmp; must allow execution)
EOF
  exit 0 ;;
esac
want="${1:-stable}"
base="${CFT_BASE:-$HOME/.local/opt/chrome-for-testing}"
index="https://googlechromelabs.github.io/chrome-for-testing"
if [[ "$want" == stable ]]; then
  want="$(curl -fsS "$index/last-known-good-versions.json" | python3 -c 'import json,sys; print(json.load(sys.stdin)["channels"]["Stable"]["version"])')"
fi
[[ "$want" =~ ^[0-9]+(\.[0-9]+){3}$ ]] || { echo "bad version: $want" >&2; exit 2; }
dest="$base/$want"
if [[ -x "$dest/chrome-linux64/chrome" ]]; then
  echo "already installed: $want"
else
  url="https://storage.googleapis.com/chrome-for-testing-public/$want/linux64/chrome-linux64.zip"
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/cft-$want.XXXX")"
  trap 'rm -rf "${tmp:?}"' EXIT
  expected="$(curl -fsSI "$url" | tr -d '\r' | sed -n 's/^x-goog-hash: md5=//Ip' | head -1)"
  [[ -n "$expected" ]] || { echo "no md5 from storage for $url" >&2; exit 1; }
  curl -fsS -o "$tmp/chrome.zip" "$url"
  got="$(python3 -c 'import base64,hashlib,sys; print(base64.b64encode(hashlib.md5(open(sys.argv[1],"rb").read()).digest()).decode())' "$tmp/chrome.zip")"
  [[ "$got" == "$expected" ]] || { echo "md5 mismatch: got $got, storage says $expected" >&2; exit 1; }
  python3 -m zipfile -t "$tmp/chrome.zip" >/dev/null
  mkdir -p "$tmp/out" && (cd "$tmp/out" && unzip -q "$tmp/chrome.zip")
  missing="$(for f in "$tmp/out/chrome-linux64/chrome" "$tmp/out/chrome-linux64"/*.so*; do ldd "$f" | grep 'not found' || true; done)"
  [[ -z "$missing" ]] || { echo "missing shared libraries:"$'\n'"$missing" >&2; exit 1; }
  "$tmp/out/chrome-linux64/chrome" --version
  mkdir -p "$base" && mv "$tmp/out" "$dest"
  echo "installed $want (md5 $got, sha256 $(sha256sum "$tmp/chrome.zip" | cut -c1-64))"
fi
prev="$(readlink "$base/current" 2>/dev/null || true)"
ln -sfn "$want" "$base/current"
echo "current -> $want${prev:+ (was $prev)}"
for d in "$base"/*/; do
  v="$(basename "$d")"
  [[ "$v" =~ ^[0-9]+(\.[0-9]+){3}$ ]] || continue
  [[ "$v" == "$want" || "$v" == "$prev" ]] && continue
  if find /proc -maxdepth 2 -name exe -lname "$base/$v/*" 2>/dev/null | grep -q .; then
    echo "kept $v (still running)"; continue
  fi
  rm -rf "${base:?}/$v" && echo "removed old $v"
done
