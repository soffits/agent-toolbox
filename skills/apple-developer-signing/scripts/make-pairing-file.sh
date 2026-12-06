#!/usr/bin/env bash
usage() {
	cat <<'EOF'
usage: make-pairing-file.sh <device-udid> <app-bundle-id> <host-name> [--out FILE] [--tools DIR] [--force]

Make a remote-pairing file for StikDebug or Husk on the computer the device is
plugged into (macOS or Linux), and place it in the app. Steps: download
idevice-tools v0.1.68 and check its sha256 (once), check the device is connected,
`remotepairing_lockdown pair <host-name> FILE` and `verify FILE <host-name>`,
upload FILE to Documents/StikJIT/pairingFile.plist in the app's container,
download it back and compare sha256. Prints PAIRING_FILE= and SHA256= lines.
The file stays on this computer.

When FILE already exists (say the upload failed on a sleeping device), a rerun
without --force keeps it: it runs `verify FILE <host-name>` and, if that passes,
skips pairing and only places the file again; if it no longer verifies, it stops.

  --out FILE   where to write the file (default: pairing-<udid>.plist in the
               state folder)
  --tools DIR  where idevice-tools live (default: idevice/ in the state folder)
  --force      re-pair although FILE exists; pairing again with the same host
               name invalidates the existing file and every copy of it

State folder: apple-developer-signing/ next to the toolbox config file
($AGENT_TOOLBOX_CONFIG, else ~/.config/agent-toolbox/config.toml).
EOF
}
case "${1:-}" in -h | --help) usage; exit 0 ;; esac
[ $# -ge 3 ] || { usage >&2; exit 2; }
set -euo pipefail

VERSION=v0.1.68
DEST=Documents/StikJIT/pairingFile.plist

die() { echo "make-pairing-file: $*" >&2; exit 1; }

udid=${1:-}; bundle=${2:-}; host=${3:-}
shift 3
conf=$(dirname "${AGENT_TOOLBOX_CONFIG:-$HOME/.config/agent-toolbox/config.toml}")/apple-developer-signing
out=""; tools=$conf/idevice; force=""
while [ $# -gt 0 ]; do
	case "$1" in
	--out) out=$2; shift 2 ;;
	--tools) tools=$2; shift 2 ;;
	--force) force=1; shift ;;
	*) die "unknown option: $1" ;;
	esac
done
case "$udid$bundle$host" in *[!A-Za-z0-9._-]*) die "udid, bundle id and host name may only use letters, digits, . _ -" ;; esac
out=${out:-$conf/pairing-$udid.plist}

sha() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

case "$(uname -s)-$(uname -m)" in
Darwin-arm64) asset=macos-arm; want=fc4c2a74a3d2899bc33a7c2ed42d367e843b9dd6854bb3b1b257274b1ce712fa ;;
Darwin-x86_64) asset=macos-intel; want=ba27ffd646a06ac411e185607343a8e8da437d1fa52a24a2d7c6411d4d8d1447 ;;
Linux-x86_64) asset=linux; want=87132c556db29b4fbaab8315f17fd0aa4eda0eee7c887ee80dad59ded68ce87f ;;
*) die "no idevice-tools build for $(uname -sm) in this script" ;;
esac

bin=$tools/bin/idevice-tools
if [ ! -x "$bin" ]; then
	mkdir -p "$tools"
	zip=$tools/idevice-tools-$asset-$VERSION.zip
	curl -fsSL -o "$zip" "https://github.com/jkcoxson/idevice/releases/download/$VERSION/idevice-tools-$asset-$VERSION.zip"
	[ "$(sha "$zip")" = "$want" ] || die "checksum mismatch for $zip"
	unzip -qo "$zip" -d "$tools/bin"
	chmod +x "$tools"/bin/*
fi

"$tools/bin/idevice_id" 2>/dev/null | grep -q "$udid" || die "device $udid is not connected over USB (unlock it, tap Trust if asked)"

if [ -z "$force" ] && [ -s "$out" ]; then
	"$bin" --udid "$udid" remotepairing_lockdown verify "$out" "$host" ||
		die "$out no longer verifies with host name $host (a newer pairing or a passcode change); --force re-pairs, which invalidates every copy of it"
	echo "keeping $out (it verifies); placing it again"
else
	mkdir -p "$(dirname "$out")"
	(umask 077; : >"$out")
	"$bin" --udid "$udid" remotepairing_lockdown pair "$host" "$out"
	"$bin" --udid "$udid" remotepairing_lockdown verify "$out" "$host"
fi

"$bin" --udid "$udid" afc --container "$bundle" mkdir Documents/StikJIT 2>/dev/null || true
"$bin" --udid "$udid" afc --container "$bundle" upload "$out" "/$DEST"
back=$(mktemp)
trap 'rm -f "$back"' EXIT
"$bin" --udid "$udid" afc --container "$bundle" download "/$DEST" "$back"
[ "$(sha "$back")" = "$(sha "$out")" ] || die "the file on the device differs from the one made here"

echo "PAIRING_FILE=$out"
echo "SHA256=$(sha "$out")"
echo "placed in $bundle at $DEST and read back identical"
