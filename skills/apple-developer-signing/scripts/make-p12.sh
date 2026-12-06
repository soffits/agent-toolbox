#!/usr/bin/env bash
usage() {
	cat <<'EOF'
usage: make-p12.sh <certificate.cer> [--key FILE] [--out FILE] [--force]

Turn the Apple Development certificate Apple returns (DER .cer, or PEM) and the
private key the CSR was made from into a p12 that static zsign and Feather can
read: 3DES key and certificate encryption with a SHA1 MAC, not the RC2 that
`openssl pkcs12 -legacy` writes. Run it in the signing folder.

  --key FILE  the private key (default: dev.key)
  --out FILE  the p12 to write (default: dev.p12); the certificate is also
              written as PEM next to it (dev.pem), and a random password to
              p12-password.txt beside it, all mode 600; the folder must exist
  --force     replace an existing p12, PEM and password file

Refuses when the certificate's public key doesn't match the key; a refused run
leaves any existing outputs as they were. Prints the
paths, the certificate's subject and expiry. Needs openssl.
EOF
}
case "${1:-}" in -h | --help) usage; exit 0 ;; "") usage >&2; exit 2 ;; esac
set -euo pipefail

die() { echo "make-p12: $*" >&2; exit 1; }

cer=$1; shift
key=dev.key out=dev.p12 force=""
while [ $# -gt 0 ]; do
	case "$1" in
	--key) key=$2; shift 2 ;;
	--out) out=$2; shift 2 ;;
	--force) force=1; shift ;;
	*) die "unknown option: $1" ;;
	esac
done
dir=$(dirname "$out")
pem=$dir/$(basename "${out%.p12}").pem
pass=$dir/p12-password.txt
[ -d "$dir" ] || die "no folder $dir"
[ -f "$cer" ] || die "no certificate at $cer"
[ -f "$key" ] || die "no private key at $key"
if [ -z "$force" ] && { [ -e "$out" ] || [ -e "$pass" ]; }; then
	die "$out or $pass already exists; a new password would orphan the p12 already handed out (--force replaces both)"
fi

umask 077
tmp_pem=$(mktemp "$dir/.make-p12.XXXXXX")
tmp_pass=$(mktemp "$dir/.make-p12.XXXXXX")
tmp_out=$(mktemp "$dir/.make-p12.XXXXXX")
trap 'rm -f "$tmp_pem" "$tmp_pass" "$tmp_out"' EXIT
if ! openssl x509 -inform der -in "$cer" -out "$tmp_pem" 2>/dev/null; then
	openssl x509 -in "$cer" -out "$tmp_pem" 2>/dev/null || die "$cer is neither a DER nor a PEM certificate"
fi
[ "$(openssl x509 -in "$tmp_pem" -noout -pubkey)" = "$(openssl pkey -in "$key" -pubout)" ] ||
	die "the certificate's public key does not match $key"

openssl rand -base64 18 | tr -d '/+=\n' >"$tmp_pass"
openssl pkcs12 -export -inkey "$key" -in "$tmp_pem" -out "$tmp_out" -passout "file:$tmp_pass" \
	-keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1
chmod 600 "$tmp_pem" "$tmp_pass" "$tmp_out"
mv -f "$tmp_pem" "$pem"
mv -f "$tmp_pass" "$pass"
mv -f "$tmp_out" "$out"

echo "P12=$out"
echo "PEM=$pem"
echo "PASSWORD_FILE=$pass"
openssl x509 -in "$pem" -noout -subject -enddate
