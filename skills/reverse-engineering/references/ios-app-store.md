# Auditing iOS App Store apps

How to get the shipped artifact of an iOS App Store app, verify what the Apple signature actually covers, and compare the decrypted binaries against public source.

## 1. Get your own encrypted IPA

Always pull an encrypted copy directly from Apple first so you have a ground-truth reference for bundle contents, version metadata, and code signatures.

Use `ipatool` (official release from `majd/ipatool`; verify its release checksum).

Its `--help` lists the commands; what it leaves out: on headless Linux, `auth login` needs `--non-interactive --keychain-passphrase <pass>` (a file-backed keychain), and a 2FA code goes in a second login with `--auth-code`; a free app still needs `purchase -b <bundle-id>` before it downloads; download with an `--external-version-id` from `list-versions` so you get the exact build.

Record the SHA-256, `CFBundleShortVersionString`, `CFBundleVersion`, and external version ID. An `.ipa` is a ZIP holding `Payload/<App>.app/`.

## 2. Get a decrypted copy

App Store Mach-O binaries are FairPlay-encrypted (`LC_ENCRYPTION_INFO_64` has `cryptid = 1` and a non-zero `cryptoff..cryptoff+cryptsize` range), so static analysis of code and Swift/ObjC metadata needs a decrypted copy of the exact same version and build.

Decrypting is circumvention of FairPlay, Apple's DRM, and in many jurisdictions that is restricted even for personal use, with security research often carved out only narrowly. Decrypt only apps you obtained legitimately, for audit and not to redistribute, and know the local rule first.

- **Apple-silicon Mac**: if the iOS/iPadOS app can be installed from the App Store on macOS, dump its decrypted binaries with `paradiseduo/appdecrypt` (current macOS requires SIP disabled for attach/dump).
- **On-device dump**: TrollStore (`TrollDecrypt`) or a jailbroken device (`frida-ios-dump`, `bagbak`).
- **Public decrypted-IPA sites** (`armconverter.com`, `decrypt.day` and similar) are the last resort, not a default: they are built around circumventing FairPlay, mostly serve cracked copies of paid apps, and put a stranger's binary in the chain. Use one only for a free app whose legality you have settled, and treat its output as untrusted until checked against your own encrypted IPA. Some require an account or block datacenter/VPN IPs.

## 3. Check what the Apple signature proves

Run the scripts in `scripts/` on every Mach-O in the bundle (main executable, `Frameworks/*.framework`, `PlugIns/*.appex`, `Watch/*.app`). If a Mach-O is universal/fat (common in Watch binaries with `arm64_32`), extract the slice with `lipo` or Python before checking.

Each script's `--help` says what it checks: `machocs.py verify` and `compare`, `cmscheck.sh`, `bundlecheck.py`.

**Key verified finding on App Store signatures:** App Store `CodeDirectory` page hashes cover the **FairPlay-encrypted** pages, not the decrypted plaintext.

- Against your own encrypted IPA, `machocs.py verify` passes 100% of `CodeDirectory` pages.
- Against a decrypted copy, `machocs.py compare` shows 0 differing bytes outside `cryptoff..cryptoff+cryptsize` apart from the 4-byte `cryptid` word (`1` → `0`), and identical code-signature blobs. The header page containing `cryptid` matches the `CodeDirectory` again only when `cryptid` is set back to `1`. Every page inside the crypt range fails the `CodeDirectory` hash once decrypted.
- `cmscheck.sh` finds the signer `Apple iPhone OS Application Signing`. Decrypted dumps normally omit the `SC_Info/` FairPlay files; non-executable resources should otherwise match your encrypted IPA byte-for-byte.

**What this proves and what it leaves open:**
- Proven Apple-signed: every byte outside `cryptoff..cryptoff+cryptsize` (Mach-O headers, load commands, non-encrypted segments, code signatures, entitlements, plists, resources), plus any binary with `cryptsize == 0`.
- Not provable from the signature: the decrypted plaintext inside `cryptoff..cryptoff+cryptsize`. Coherent `swift-dump`/`class-dump` output confirms a real decryption, not the absence of a targeted patch.
- To close that gap, obtain a second independent decryption of the same build (an Apple-silicon Mac, an on-device dump, or another source) and byte-compare the decrypted Mach-Os.

## 4. Compare the decrypted build against public source

Pin the closest release tag or commit using `CFBundleShortVersionString`, `CFBundleVersion`, `DTXcode`/`DTXcodeBuild` from `Info.plist`, and the App Store release date. Private CI build numbers are often not derivable from public commits, so label the commit choice as inferred unless a commit hash is embedded.

1. **Swift modules and types**: dump Swift metadata (`swift-dump` or parsing `__TEXT,__swift5_types`) and diff module and type names against the source tree. Account for generated code (protobuf, FlatBuffers, intents, `ResourceBundleClass`), pinned SPM packages, submodules, and committed prebuilt `.xcframework` binaries. List every opaque prebuilt separately.
2. **Objective-C classes and protocols**: dump with `class-dump` (or parse `__DATA_CONST,__objc_classlist` / `__objc_protolist`) and diff against source, submodules, and Apple system protocols. Explicitly check for unmentioned analytics, crash, ad, or debug SDKs (Firebase, Crashlytics, Sentry, Amplitude, Mixpanel, AppsFlyer, Adjust, Facebook, FLEX).
3. **URL hosts and endpoints**: run `strings` alongside `scripts/smallstrings.py <macho>` on every arm64 binary. Swift encodes string literals of 15 UTF-8 bytes or fewer inline as `MOVZ`/`MOVK` immediates in `__TEXT,__text`, which `strings` misses (short path segments like `regdate/`, header names, short fragments). Trace every host back to source, a submodule, or a prebuilt. Strings assembled at runtime still require checking callers in a disassembler.
4. **Embedded config and plists**: inspect `Info.plist` (ATS exceptions like `NSAllowsArbitraryLoads`, `UIBackgroundModes`, URL schemes, `PrivacyInfo.xcprivacy`) and search frameworks and resources for compiled-in config JSON, API keys, endpoints, and pinning keys.
5. **Entitlements**: extract `ent-*.bin` and `entder-*.bin` with `scripts/machocs.py dump <macho> <workdir>` for the main app and each extension, then check App Groups, iCloud containers, APNs, Keychain access groups, Siri, CarPlay, and notification capabilities against the repo's build definitions.

State clearly what depth the check reached (symbols, types, strings, config, and entitlements versus instruction-level diff, and which C/C++ submodules or prebuilt frameworks were checked only by strings).

## 5. Why a byte-exact rebuild is not realistic

Rebuilding from source requires the exact macOS and Xcode build (`DTXcodeBuild`), matching build tool versions (e.g. Bazel/SPM pins), the exact commit, and the publisher's private build config (bundle ID, team ID, API keys). Even with all of those, Apple re-signs App Store submissions and FairPlay-encrypts the executable segments. At best, a local build can be compared against a decrypted dump at the section or symbol level, with noise from build numbers, embedded paths, and nested targets. The hard blockers are Apple signing, FairPlay encryption, and build determinism rather than missing private config.
