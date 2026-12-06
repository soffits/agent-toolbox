# Recommending apps and sources

## App Store first

If the app is on the user's App Store region, install it from there: auto-updates, no certificate use, no PPQ, and it survives certificate expiry. A source's copy (AltStore's Delta, for example) exists only for regions without the app. Feather is for what the store doesn't have. Check the store live: `itunes.apple.com/lookup?bundleId=...&country=<cc>`. Sources the user has refused stay out of every list.

## Check sources live

- Fetch each source JSON, count the apps, take the newest `versions[].date`, and drop dead or stale ones: a third of community lists are.
- Sample a few entries of huge repos and leave out repos of cracked paid apps ("Injected with Premium"): they redistribute apps against their licence, and their IPAs are unaudited third-party mods.
- For open-source apps, check the GitHub repo: stars, last push, licence, and whether releases ship an `.ipa`.
- Mention JIT up front for emulators and VMs (UTM full, Dolphin-class, PPSSPP need it; StikDebug is the on-device enabler).
