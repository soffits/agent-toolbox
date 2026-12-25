---
name: apple-developer-signing
description: "Use when signing or sideloading iOS apps, using App Store Connect, or making a Husk/StikDebug pairing file."
license: AGPL-3.0-or-later
compatibility: "Shell scripts and openssl. Needs an Apple developer account; a Mac or Linux computer the device is plugged into only for pairing files."
---

# Apple Developer signing and App Store Connect

Read `local.md` next to this file first when it exists: this install's account records (IDs, expiry dates, key ID), devices (UDIDs, what is installed, Feather sources), where the signing files and key live, and how files reach the user.

## Needs

- A paid Apple Developer account and an App Store Connect API key: a Team Key with the Admin role (certificates and profiles over the API need it), handed over as a `.p8` through a private route. Move it into a private folder, check its hash, delete the hand-over copy.
- `asc` ([App-Store-Connect-CLI](https://github.com/rorkai/App-Store-Connect-CLI), one Go binary for nearly all of App Store Connect; prefer it to fastlane), `zsign` (static musl build, same engine as Feather), `openssl`, and `cloudflared` for temporary HTTPS delivery.
- Auth: load the key's env file (key id, issuer id, `.p8` path) with `set -a` and export `ASC_BYPASS_KEYCHAIN=1`.

## How

1. Test the auth with a read (`asc certificates list`) before writing anything.
2. Sign: `zsign -k dev.key -c dev.pem -m <profile>.mobileprovision -o out.ipa in.ipa`.
3. Verify the output (`unzip -l` or Python `zipfile`): `Payload/*.app/embedded.mobileprovision` contains the UDID and `_CodeSignature/` exists.
4. Deliver over OTA (Safari, itms-services) and hand the p12 and profile over as one zip: `references/delivery.md`.

## Watch out

- Review submission, releases, pricing, users and revoking certificates wait for the account holder's go-ahead. The key is for devices, bundle IDs, capabilities and development profiles for sideloading.
- Apps stop opening when the certificate expires: set a renewal reminder a few weeks before.
- `asc` sends telemetry by default: `asc telemetry disable` after any reinstall.
- Hand out only 3DES p12s. Static zsign has no OpenSSL legacy module and can't read the RC2 p12s that `openssl pkcs12 -legacy` writes; Feather may share the limit.
- Send the p12 and profile together in one `.zip`, never as bare links: Safari installs a bare .p12 as a system profile and calls a bare .mobileprovision "damaged". Feather asks for the p12 password at import; give it the way you give secrets, not as plain chat text.
- One profile per device: a profile can't gain devices in place, so a shared one forces every device to re-import whenever one is added or removed.
- Apple's model identifiers don't match the marketing name (`iPhone15,2` is an iPhone 14 Pro): map the identifier before naming the device, since a wrong name sends the profile to the wrong device.
- A new or reinstalled Feather needs the shared PPQ suffix set before it signs anything (`references/feather.md`).
- OTA installs open only in Safari over HTTPS. Close the server and tunnel and delete the folder once the install is confirmed, and schedule a one-time cleanup when you start them, in case the confirmation never comes.
- Wildcard profiles carry only keychain groups and `get-task-allow`: no push, App Groups, iCloud, Sign in with Apple or associated domains. Fix per app only when something is missing (explicit bundle ID, `asc bundle-ids capabilities add`, its own profile), and say up front that push often still fails: the app's push server trusts only the official bundle ID and certificate.
- Building and installing with Xcode on someone's Mac from a remote shell (SSH, a tunnel) fails at signing: the login keychain and the Xcode account live in their desktop session, which `launchctl asuser` does not reach. Build unsigned there and sign each device's copy with `rcodesign` from a `.p12` and the provisioning profile kept as files; Metal pipeline archives (`.mtl4a`) carry a Mach-O header but are data, so seal them as resources instead of signing them. Without those files, give them a script to run in their own Terminal. Chain build and install with `&&`, never `;`, since after a failed build `;` installs whatever old app is still on disk; and never pass `-allowProvisioningDeviceRegistration` from a remote run, since it registers devices on the developer account.
- Feather adds sources one URL at a time (a multi-line paste fails): give each source URL in its own code block.

## When

- Before the first signing for an account (key, CSR, certificate, p12, profile), read `references/first-time-setup.md` (it uses `scripts/make-p12.sh`).
- Before delivering to a device, adding a device or re-sending signing, read `references/delivery.md`.
- Before answering a Feather question (PPQ, stuck on "Ready", server type, JIT, LiveContainer, sources), read `references/feather.md`.
- Before making a pairing file for Husk or StikDebug, read `references/husk-pairing-file.md` (run `scripts/make-pairing-file.sh`).
- Before a TestFlight or App Store upload, a beta review or an App Review reply, or when a bug shows only in the TestFlight or device build, read `references/testflight-release.md`.
- Before giving an app its own iCloud container (iCloud Documents or CloudKit), read `references/icloud-container.md`.
- Before recommending an app or a source, read `references/recommending-apps.md`.
