# TestFlight and App Store releases

Keep each app's records (app id, group ids, links, state) with its project. Auth: the `asc` env in SKILL.md.

## Before the first upload

- The App Store Connect **app record cannot be created over the API**; it needs the Apple ID web login with 2FA (`asc web apps create`, or the website: Apps, +, New App, tick every platform, pick the existing Bundle ID). The account holder clicks it themselves (about a minute; the field meanings: Name is public and unique store-wide, Primary Language is the fallback store page, SKU is private, User Access Full is fine for a one-person team). Don't ask for their Apple ID password: it opens their whole Apple account, not just the developer side, and everything else here works with the API key. Verify the record with `asc apps list` before tagging.
- Repo-side CI secrets for a tag-triggered release workflow: the stored Admin team key as `APP_STORE_CONNECT_KEY` (full .p8 text), `APP_STORE_CONNECT_KEY_ID`, `APP_STORE_CONNECT_ISSUER_ID` (`gh secret set ... -R <repo>`); no new key is needed. Check the workflow only uses them on a tag push, so pull-request CI from a public repo can't read them. The release notes step reads the changelog section for the tag, so the version heading must exist before the tag.

## Upload failures

- ITMS-90208 / "embedded framework not supported" for a binary that is really a static library wrapped in a `.framework` (some vendors' xcframeworks): Xcode still copies it into the app and App Store Connect rejects the copy. Delete that framework folder from the `.xcarchive` between archive and `-exportArchive`; the export re-signs the app. Record the reason in the project's decisions doc.
- After a fix, re-tag the same version on the new commit (delete the release and tag first) when users saw nothing different; the other platform's build can re-upload under a new build number.

## TestFlight

- Processing takes minutes to half an hour after a successful upload; poll `asc builds list --app <id>`.
- Internal group: `asc testflight groups create` then add testers; only members of the developer team can use it, no review. A tester outside the team would have to become a team member (lowest role), which also shows them every app's back office.
- External group (testers outside the team): `asc testflight app-localizations create --locale en-US` (feedback email, privacy URL, description), `asc testflight review edit --id <app>` (contact, notes, demo account), `asc testflight groups create --public-link-enabled`, then `asc builds add-groups --build-id <b> --group <g> --submit --confirm` for each build. Read the state with `asc testflight review submissions view --id <build>` (`betaReviewState`). Beta review usually finishes within a day; until approved the public link says "This beta isn't accepting any new testers right now", which is normal. Family Sharing plays no part: every tester accepts the invite or opens the link. Builds expire after 90 days; the OS minimum of the build limits devices.
- Beta review of a client for an account-based service (a chat or social-network client, say): an app that shows nothing before sign-in goes to review only with a working demo account or a demo mode. A note asking reviewers to use their own account gets it rejected under guideline 5.6 ("features intentionally hidden"), a fraud category whose repeats can put the whole developer account at risk, so don't resubmit until the account exists. A service's test-server logins can stop working without notice, so a spare real account is the usual answer, never a test-number login hook. Apple may send no mail about a beta rejection: read it with `asc web review threads --app <app>` and `asc web review show --app <app> --thread-id <id>`. Submit with the `add-groups --submit --confirm` command above and read the state back.
- To follow the review: a scheduled check every two hours that reads `betaReviewState` and notifies only once it leaves WAITING_FOR_REVIEW or IN_REVIEW; delete it when the state changes.

## App Review

- "Information Needed" under Guideline 2.1 for an app that uses the microphone or camera asks for a screen recording on a physical device with the latest OS. Read the whole message with `asc web review show --app <id> --submission <id> --plain-text`. The Review Notes stay editable while the submission is WAITING_FOR_REVIEW; attach the video to the review details, then resubmit.
- Making that recording without anyone's real data: a debug-only scripted tour in which the app records only itself (macOS: ScreenCaptureKit on its own window, no permission prompt; iOS: ReplayKit started from an in-app card), a public speech clip fed in place of the microphone, and a separate bundle id so no real user data appears. Say in the Review Notes that the video is a scripted demo build with a sample audio clip, and why (real data and a live microphone can't be used on a review take). `devicectl` can't record the screen or set the status bar over the network.
- When a person has to hold the phone for the take, put every instruction inside the app: a message or notification on the same phone backgrounds the app and ends the recording.

## CloudKit and the account

- iCloud (CloudKit) containers cannot be deleted once made; the only tidy-up is hiding them in CloudKit Console (Manage Containers), which needs the Apple ID web login. Keep the container named in the app's `.entitlements`.
- TestFlight and App Store builds use the CloudKit Production environment: the schema must be deployed from Development ("Deploy Schema Changes") or iCloud sync fails in those builds.
- The developer backend never shows which apps are installed on a device. Xcode automatic signing registers an `XC ...` Bundle ID per app, which is how a sideloaded app can leave a trace there.

## A bug that shows only in the device build

- When code passes on the Mac, Catalyst and the simulator but misbehaves in the TestFlight or device build, stop reading source and get a device log: ship one build with one-line debug-log lines at each place the value can be lost (kinds, flags, field names; never names or message content), have the tester send the log, then remove the lines with the fix. The device build (its pinned Xcode, optimized) can differ from every local run, so guessing from source can burn a day.
- Ask the tester for the one thing that splits the paths (a log, not a screenshot of the symptom), and give the steps to get it from the app's source, never from memory. In apps built on Telegram-iOS: tap the Settings tab icon in the bottom bar (not the version line) about ten times quickly to open the Debug page, check "Log to File" (on by default in TestFlight builds), then Send Logs > Via Telegram.
