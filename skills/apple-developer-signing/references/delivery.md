# Delivering signed apps and signing files

## OTA install without a computer (itms-services)

Serve three things over HTTPS: the IPA, a `manifest.plist` (bundle-identifier, bundle-version, title, IPA URL) and an `index.html` linking `itms-services://?action=download-manifest&url=<url-encoded manifest URL>`.

1. Run `python3 -m http.server 8765 --bind 127.0.0.1 -d <dir>` and `cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8765` as background processes. Start them by full path: background shells may lack your tools folder on `PATH`.
2. Put the files under a random path segment and an empty `index.html` at the root, so a directory listing doesn't reveal it.
3. Open the link in Safari on the device.
4. When the install is confirmed, stop both processes and delete the folder. Schedule a one-time cleanup when you start them.

## Handing over the p12 and profile

Zip the `.p12` and the `.mobileprovision` together. The zip lands in Files, a tap unzips it, and Feather imports both. Feather asks for the p12 password at import: say where it is or give it in the same message, through the route you use for secrets. `make-p12.sh` writes the password to `p12-password.txt` beside the p12.

## New device

1. Ask only for the UDID (a UDID lookup site in the device's Safari). Check for an existing device note first.
2. Map the reported model identifier to the marketing name before naming the device or asking about it (`iPhone15,2` is an iPhone 14 Pro, `iPad13,4` an 11-inch M1 iPad Pro), and create a note for the device in the same turn.
3. Register it, create a profile for that device alone, download it, re-sign Feather for it, and deliver the profile and p12 as one zip. Other devices are untouched.
4. Set Feather's shared PPQ suffix on the new device before signing anything there (`references/feather.md`).
5. If an old shared profile exists, replace it with per-device ones. Every device then imports its new zip once. Already-installed apps keep working, but signing new apps or updates with the deleted profile fails.

## Re-sending an existing device's signing

No new profile is needed. Zip `dev.p12` and that device's `wildcard-dev-<device>.mobileprovision` in a temporary folder, send it through the install's file route, check that it arrived, then delete the copy. Give the p12 password and the profile's real expiry (the certificate's expiry is the limit).
