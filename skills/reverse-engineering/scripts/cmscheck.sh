#!/bin/sh
set -e

usage() {
  cat <<'EOF'
Usage: cmscheck.sh <macho> <workdir>

Dump code-signature blobs from <macho> into <workdir>, verify the CMS blob over
CodeDirectory slot 0 up to the pinned Apple Root CA, and verify that the signed
cdhashes plist (1.2.840.113635.100.9.1) matches every CodeDirectory slot.
EOF
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac
if [ "$#" -ne 2 ]; then
  usage >&2
  exit 2
fi

here=$(dirname "$0")
m=$1
w=$2
mkdir -p "$w"
rm -f "$w"/cert*.pem
python3 -I "$here/machocs.py" dump "$m" "$w"
openssl pkcs7 -inform DER -in "$w/cms-10000.bin" -print_certs 2>/dev/null \
  | awk -v d="$w" '/BEGIN/{n++} n{print > (d "/cert" n ".pem")}'

root=""
for c in "$w"/cert*.pem; do
  [ -f "$c" ] || continue
  fp=$(openssl x509 -in "$c" -noout -fingerprint -sha256 | cut -d= -f2)
  if [ "$fp" = "B0:B1:73:0E:CB:C7:FF:45:05:14:2C:49:F1:29:5E:6E:DA:6B:CA:ED:7E:2C:68:C5:BE:91:B5:A1:10:01:F0:24" ]; then
    root=$c
  fi
done
[ -n "$root" ] || { echo "NO_APPLE_ROOT"; exit 1; }

leaf=$(openssl x509 -in "$w/cert1.pem" -noout -subject | sed 's/.*CN = //')
v=$(openssl cms -verify -binary -inform DER -in "$w/cms-10000.bin" -content "$w/cd-0.bin" -CAfile "$root" -purpose any -out /dev/null 2>&1 | tail -1)

plist=$(openssl cms -cmsout -inform DER -in "$w/cms-10000.bin" -print 2>/dev/null | python3 -I -c '
import plistlib, re, sys
t = sys.stdin.read()
i = t.find("1.2.840.113635.100.9.1")
if i < 0:
    sys.exit(0)
seg = t[i:i + 20000]
hexs = "".join(re.findall(r"^\s+[0-9a-f]{4} - ((?:[0-9a-f]{2}[ -]){1,16})", seg, re.M))
b = bytes.fromhex(hexs.replace("-", " ").replace(" ", ""))
end = b.find(b"</plist>")
p = plistlib.loads(b[:end + 8])
print(" ".join(h.hex() for h in p["cdhashes"]))
')

calc=$(python3 -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import machocs
with open(sys.argv[2], "rb") as f:
    d = f.read()
info = machocs.parse_macho(d)
print(" ".join(cd["cdhash"].hex() for _, cd in machocs.code_dirs(machocs.parse_superblob(d, info["cs"]))))
' "$here" "$m")

[ "$plist" = "$calc" ] && hm=CDHASHES_MATCH || hm="CDHASHES_DIFFER plist=[$plist] calc=[$calc]"
echo "$v | signer=$leaf | $hm"
