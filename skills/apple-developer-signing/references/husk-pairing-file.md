# Pairing files for Husk and StikDebug

Husk's built-in StikJIT and StikDebug read one file, `Documents/StikJIT/pairingFile.plist` in the app's own folder: a remote-pairing (RPPairing) plist with `public_key`, `private_key` (32-byte Ed25519 keys) and a non-empty `identifier`. A classic lockdown pairing plist (`HostID`, `HostCertificate`...) is rejected ("missing field `public_key`", "not a remote pairing file"). Newer iOS 27 can make it on the device itself (Settings > Privacy & Security > Developer Mode > "Pair with Husk"); for several devices, or none that can, make it from a computer the device is plugged into.

## Procedure

Run `scripts/make-pairing-file.sh <device-udid> <app-bundle-id> <host-name>` (`--help` for the steps and options) on the computer with the USB cable (macOS or Linux; a remote computer over ssh works). For Husk the bundle id is `com.husk.app`.

Before: the device is unlocked, plugged in by USB, trusts that computer already (otherwise `idevice-tools pair <udid> -n <name>` and Trust plus passcode on the device first), and Developer Mode is on (`idevice-tools --udid <udid> amfi status`). Someone plugs the device in and taps Trust; the rest needs no password and no sudo.

After: copy the file to a private folder with `scp`, delete it on the computer, note it in the device's notes. It is a secret: a private key with developer-service access to the device, so never send it through chat.

## Gotchas

- The same host name re-pairs and replaces that host's record on the device, which invalidates the previous file made with that name. Use one host name per computer and remake only when needed: a rerun keeps an existing file that still verifies and only places it again; `--force` re-pairs.
- Changing or resetting the device passcode, or a newer pairing with the same host name, makes the file invalid; run the script again.
- A sleeping device fails the AFC step: wake and unlock it and rerun without `--force`; the rerun keeps the file, checks it still verifies and only places it again.
- Husk's own on-device pairing uses its own identifier and does not clash with a file from a computer.
- Fallbacks: `idevice-tools --udid <udid> rppairing pair <host> <out>` (tunnel path, Trust prompt on the device); pymobiledevice3 `lockdown remotepairing --pair` writes a file without `identifier`, which has to be added by hand (UUIDv3 of the host name in the DNS namespace, uppercase). GUI tools iloader and idevice_pair make the same file but can't be driven over SSH.
- Source of these facts: Husk's `JITSetup.swift` (the file check), idevice 0.1.68 `tools/src/remotepairing_lockdown.rs`, StikDebug's pairing-file guide.
