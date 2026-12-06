# Feather depth

Answer Feather questions from its source when unsure (`git clone --depth 1 https://github.com/khcrysalis/Feather`; settings live in `Feather/Backend/Observable/OptionsManager.swift`), not from forum lore. Delete the clone afterwards.

## PPQ and PPQCheck

- `PPQCheck: true` is set by Apple in every profile for teams created after mid-2021. It's inside the Apple-signed profile, so it can't be turned off; tools that flip it produce a profile iOS rejects.
- Effect: dev-signed apps check in with `ppq.apple.com` at install/first launch and roughly weekly; apps won't open offline the first time; Apple can reject one app or the whole profile. Blocking `ppq.apple.com` makes the apps fail to launch.
- Whether an App Store-matching bundle ID gets a cert flagged is disputed: Feather's author said its PPQ Protection came from hearsay, and a reverse-engineering write-up says the request carries only a CDHash-based ID; some paid-account users still report flags. Say "unknown" plainly, don't overstate either way.
- A development certificate is for installing your own apps on your own registered test devices. Re-signing other publishers' App Store apps with it breaks Apple's developer agreement, so don't.
- Recommendation for a paid account: PPQ Protection is about bundle-ID clashes for apps you may install (for example your own app also on the App Store), so keep it on for those and decide once. It appends a random suffix generated once and stored in settings, so updates keep the same bundle ID and keep data. Data is lost only if the suffix is regenerated, Feather is reinstalled/reset (re-enter the saved suffix), or the toggle is flipped for an already-installed app. Keep one shared suffix on all of a person's devices and write it down in the device notes.
- Where the suffix lives: Settings → Signing Options → the text-box icon at top right; the menu shows the current suffix with Copy and Change (Change opens a text field, Save applies). Give this exact path; it is easy to miss.
- The suffix breaks apps that name things after their own bundle ID inside the IPA, above all background tasks (`BGTaskSchedulerPermittedIdentifiers` in Info.plist): iOS refuses a task id that no longer matches the signed bundle ID, so the app gets suspended ~30 s after going to the background and its banner/Live Activity never shows. A pairing or JIT helper that matches its own bundle ID breaks the same way and works once re-signed without the suffix. For apps not on the App Store, the PPQ worry doesn't apply, so sign them with PPQ Protection off when such a feature fails (a separate install from any suffixed copy: delete the old one so Settings' pairing entries point at the right app).
- Every Feather install generates its own suffix. A new or reinstalled Feather must get the shared value before signing anything; apps already signed with a different suffix install as a separate app on the next update (losing data), so delete and re-sign them instead.

## Settings worth changing

PPQ Protection on, install after signing on, delete IPA after signing on. iPad fullscreen and file sharing per app as needed. Leave tweak injection and Experiments at defaults.

## Install stuck on "Ready"

Signing succeeded; the local install server failed. Feather serves the IPA from `app.localhost.direct` (resolves to 127.0.0.1) with a bundled TLS cert. In order: Settings → Server Options → Update Local Certificate; switch local/online install method; turn off VPN / DNS filters / ad blockers (NextDNS rebinding protection, AdGuard, iCloud Private Relay) or allowlist `app.localhost.direct`; reboot.

## Server Type (Settings → Installation → Server & SSL)

From Feather's source (`ServerInstaller+Compute.swift`, `ServerView.swift`; recheck it if Feather updates): **Fully Local** serves both manifest and IPA over HTTPS from Feather's own server, using the downloaded `backloop.dev` cert (Update SSL Certificates). **Semi Local** serves the IPA over plain HTTP from the phone and gets the manifest from `https://api.palera.in/genPlist?...`, so iOS shows "api.palera.in would like to install <app>"; that prompt is normal in this mode. palera.in gets the bundle ID, name, version and local URL, not the IPA. "Only use localhost address" works only in Semi Local and just makes the IPA URL `127.0.0.1` instead of the LAN IP; the palera.in manifest stays. To skip palera.in, use Fully Local; Semi Local is the fallback when Fully Local stalls.

Fully Local depends on the public `*.backloop.dev` cert pack (`https://backloop.dev/pack.json`, A 127.0.0.1 / AAAA ::1). When that pack's cert has expired, Fully Local sticks on "Ready" and Update SSL Certificates can't help; Semi Local still works. Check the pack's `info.notAfter` before blaming the phone.

Own cert is possible: Feather's TLS reads `server.crt` (full chain), `server.pem` (key) and `commonName.txt` (server hostname) from its Documents folder (Settings → Misc → Open Documents) before its bundle, so a Let's Encrypt cert (DNS-01, e.g. `lego` with Cloudflare) for a name with A 127.0.0.1 works, but needs renewing. The most reliable method (Feather wiki Troubleshooting) is **idevice**: a pairing file from `jkcoxson/idevice_pair` on a computer plus the LocalDevVPN app, no outside server.

## JIT and pairing files

Apps that need JIT (emulators, Husk, Amethyst) get it from StikDebug-style tools that talk to the device's own developer services through a pairing record. Two ways to get one, on-device pairing or a pairing file made on a computer: `references/husk-pairing-file.md` (GUI makers: `nab138/iloader` "Manage Pairing File", `jkcoxson/idevice_pair`). On-device pairing hangs at "Pairing" when a proxy VPN grabs local traffic or Wi-Fi is off; the pairing file avoids all of that and is the usual fallback. 'Play without JIT'-style features that ask for a certificate take the `dev.p12` the app was signed with (Feather's "Import .p12", not the SideStore/AltStore buttons), with the password `make-p12.sh` wrote beside it.

## LiveContainer

It is a launcher, not a sandbox: guest apps share LiveContainer's own sandbox and it can read all their data, so isolation is weaker than normal installs. Its main point is beating free-account limits (3 apps / 10 App IDs / 7 days), which a paid account doesn't have. Useful only for running two copies or versions of one app, or iPad multitasking windows. Guest apps don't register their bundle IDs with the system, so PPQ bundle-ID worries don't apply inside it. With a dev cert it needs a profile containing an App Group for multitasking; only use the official open-source build.

## Sources

Best open-source source: AltGallery (`https://raw.githubusercontent.com/bebound/AltGallery/refs/heads/master/all-apps.json`), auto-rebuilt from each project's official GitHub release, download links point at the original repos. Per-app official sources (AltStore, UTM, Provenance, iSH, Aidoku) are fine too. When an app is in several sources, prefer AltGallery or the author's own. Keep the list in use, with live counts, in the device notes.
