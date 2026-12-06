# First-time setup (no Mac needed)

1. Make a private key and CSR with `openssl genrsa` and `openssl req` (subject email, CN, C) in a private signing folder outside any repo; the key never leaves it.
2. The account holder uploads the CSR as an Apple Development certificate (or `asc certificates create` once the API key works) and returns `development.cer`.
3. In the signing folder run `scripts/make-p12.sh development.cer` (`--help`): a 3DES p12, a random password in `p12-password.txt`, and a refusal when the certificate doesn't match `dev.key`.
4. With `asc`: register the device, create the wildcard bundle ID (`*`) and an `IOS_APP_DEVELOPMENT` profile, download it. Read it back (devices, expiry, PPQCheck) with `openssl smime -inform der -verify -noverify` and plistlib.
5. Sign Feather itself with zsign (download its release IPA, check the GitHub sha256 digest), deliver it over OTA, then the p12 and profile as a zip (`references/delivery.md`).
6. Record IDs and expiry in the device notes, and set a renewal reminder a few weeks before the certificate expires: apps stop opening after it.
