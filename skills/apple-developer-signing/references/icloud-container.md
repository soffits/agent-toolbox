# An iCloud container for a sideloaded or development-signed app

For an app that keeps data in iCloud Documents or CloudKit under its own App ID. The wildcard profile can't carry iCloud, and ad hoc signing can't hold the iCloud keys.

## Order

Do these three before making any profile, since assigning the container invalidates the App ID's existing profiles:

1. Turn the capability on: `asc bundle-ids capabilities add --capability ICLOUD` with the `XCODE_6` setting.
2. Create the container: `asc web icloud-containers create --identifier iCloud.<bundle id> --name <Name> --confirm`. It is permanent (containers can't be deleted, only hidden in CloudKit Console).
3. Assign it to the App ID. `asc` 7.18 has no command for this: `asc web bundle-ids capabilities enable --associations-json '{"cloudContainers":["<container id>"]}'` refuses the name because Apple's capability metadata declares no association for ICLOUD. What works is a local build of the CLI with that one association name allowed in `internal/web/developer_capability_associations.go`, run with the same `--settings-json` as step 1. It reports "could not be verified" although the assignment landed, so read it back with `asc web bundle-ids view` (the ICLOUD capability's `cloudContainers`). Check first whether a newer `asc` has gained an assign command.

## Profiles and signing

- Make new profiles after step 3, one per device. A Mac needs its own `MAC_APP_DEVELOPMENT` profile, embedded as `Contents/embedded.provisionprofile`, and a team signature.
- Sign with the three keys the profile grants: `com.apple.developer.icloud-container-identifiers`, `com.apple.developer.ubiquity-container-identifiers` and `com.apple.developer.icloud-services` (`CloudDocuments` and/or `CloudKit`). On the Mac the app id key is `com.apple.application-identifier`. Read the result back with `codesign -d --entitlements -`.
- How to tell it works on a Mac: `~/Library/Mobile Documents/iCloud~<bundle id with ~ for .>` appears at the app's first launch (its contents can't be listed over SSH).
- TestFlight and App Store builds use CloudKit's Production environment: `references/testflight-release.md`, "CloudKit and the account".
