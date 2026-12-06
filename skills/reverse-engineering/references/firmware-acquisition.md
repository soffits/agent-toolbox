# Read-only firmware acquisition

## Getting the firmware

1. Confirm the device's exact model, installed version and region from existing records. Keep device firmware separate from phone plugins, manuals and another model's image; matching brand names don't mean the files match.
2. Read the updater client's source before making a request. Separate metadata reads, file downloads, update triggers and automatic-update settings. A method called `update` may be read-only or may flash the device; follow its HTTP request and call sites rather than guessing from its name.
3. Query update metadata using the saved credentials and read-only APIs. Inspect the raw response before concluding that no URL exists: a typed client may discard unknown fields.
4. If a download URL exists, download to the analysis machine, not the appliance. Check size and model/version match, hash the bytes, and identify the container before choosing unpackers. Never trigger a device install just to get a download URL.
5. If metadata has no URL, search public catalogues and updater sources right away without asking again. Report catalogue coverage and gaps separately. A compatibility report is not a firmware archive, and a miss doesn't prove an image doesn't exist. Search beyond default-branch filenames: release assets, forks, issue attachments and community archives. Check whether recursive tree listings were truncated before calling an inventory complete. Track what was already checked so the next pass moves forward.
6. Next, check static app/plugin code as a lead. Keep a phone artifact labelled as phone code; firmware-related strings inside it aren't the firmware itself.
7. Get Android APKs through a normal vendor or mirror release → variant → download flow. If one mirror fails, try another. Hash the bytes, check package/version, and run `apksigner verify --verbose --print-certs` to compare the signer fingerprint with published records.
8. Decompile the updater interfaces, response classes and bridge methods with JADX before running it on the whole app. Keep partial output if a broad run fails, then decompile the missing classes separately instead of rerunning everything.
9. Join native and phone-plugin paths: trace exported methods to the actual request, host, auth and caller. A URL used by a voice-package screen may point to audio or to firmware; check the returned bytes.

## User-built firmware and attachment handoff

1. Read the builder form before giving directions. Pick the archive output meant for offline filesystem inspection; a FEL or rescue image often doesn't include vendor userspace. Use a dedicated research public key if the form wants one, and never ask anyone for their private key.
2. Check the build output, checksum sidecar and modification diff separately. A diff lists changes only; a file missing from it was unchanged.
3. If chat rejects a large archive, use a direct URL or the install's private file route (`local.md`). Keep the checksum's filename as-is.
4. Check the received bytes against the checksum and record SHA-256. Check model/version from the extracted metadata and inspect archive paths before extracting.
5. Keep community modifications and generated SSH host keys distinct from stock firmware behavior.

## From an update container to analyzable contents

1. Verify the downloaded hash, then check container record lengths, offsets and embedded digests against the bytes. Matching content hashes show consistency, not a vendor signature.
2. Carve readable components using their format's file-backed ranges; inspect ELF headers and imports with `readelf` and static disassembly. Keep plaintext headers, executables and opaque payloads distinct in reports.
3. Trace decryption config through arguments, file descriptors and parent/child IPC. If keys come from another component, map the receiving fields, transforms and call sites, then check the container for candidate config blocks, trailers and embedded components. Test layout or encoding ideas against offsets, lengths and digests; high entropy alone isn't proof of encryption.
4. Check what community unpackers expect as input: a script that wants an already-decrypted ZIP solves repacking, not decryption. Match the format and generation, not just the brand.
5. With no decrypted dump, build a comparison set and use decrypted filesystems of related models for missing loader components: `opaque-firmware-containers.md` (corpus, loaders, rescue images).
6. Once contents are readable, map startup config to processes, listen addresses, request parsers, auth and sensitive actions. An imported shell function or missing signature symbol alone isn't a vulnerability; trace inputs and upstream checks.
