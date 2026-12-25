# Which browser and profile

- Name the product exactly: Google Chrome stable, Chrome for Testing, Chromium and Brave are different products, and a `Chrome/` version string or a Chrome-looking window fits all of them.
- To read profile names, take only `profile.info_cache` from the data dir's `Local State` (directory → `name`). Leave the rest of the file unprinted and unedited while the browser runs.
- To confirm a tab's profile by hand, its `chrome://version/` page has `#profile_path`.
- CDP's `defaultBrowserContextId` is the `Default` profile. `Target.createTarget` can't open tabs in another profile's context (it isn't a CDP-made one), so `browser new` hands the URL to the launcher with `--profile`.

## Downloads

- CDP `Browser.setDownloadBehavior` is not applied to tabs of a non-default profile (the file lands in the profile's default folder). Attach to the tab's target (`Target.attachToTarget` with `flatten: true`), send `Page.setDownloadBehavior` with `allow` and an own `downloadPath` on that session, and wait for a file in that folder without a `.crdownload` sibling and with a stable size.
