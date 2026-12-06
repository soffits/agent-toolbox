# Releasing an extension (GitHub release, Chrome Web Store)

Use when the maintainer says "release", "beta", or that they will upload to a store. The Release paragraph in SKILL.md has the always-on rules. Store rules, field names, limits and versions below were checked 2026-12-06; recheck before relying on them.

Contents:

- Merging and release jobs; main stays green; dependency updates
- Pre-release gate
- Publishing through CI; final release after betas; test pre-releases; re-releasing a version
- Chrome Web Store: listing, privacy tab, assets, review results, resubmitting, automatic submission
- Safari / Mac App Store
- Icon design

## Merging and release jobs

- When asked whether a build is on GitHub yet, say where it is (local only, last published tag) and offer the two ways forward: publish the pre-release now, or hand over a test zip first. Once the maintainer says publish or merge on green, skip preview rounds: PRs, CI, merge, bump, tag.
- A release tied to a fix ("release once fixed"): chain `merge-when-green.sh` and the pre-release in one background job (merge first, release only on exit 0) and report the link without asking again. If approval comes after a merge watcher is already running, don't start a second merge: launch one job that waits on the watcher's PID (`while kill -0 <pid>; do sleep 20; done`), pulls, checks that main's run of HEAD is `success` and that HEAD is the expected merge commit, then runs `scripts/release-prerelease.sh`.
- A feature round that leaves only polish issues (no breakage, tests green): recommend shipping and list the rough edges for the next release. Holding back a big improvement for polish delays everything behind it.

### The skill scripts (use these, never scratch copies)

- One PR: `scripts/merge-when-green.sh`; a version bump and tag: `scripts/release-prerelease.sh`; several finished branches in order, optionally then the release: `scripts/merge-chain.sh`. Each one's `--help` gives arguments, exit codes and (merge-chain) the spec file format.
- Run them as background jobs so a release doesn't wait on a reply turn; add a scheduled follow-up only when it may outlast ~30 minutes or an agent restart. `release-prerelease.sh` stops at the tag: read the release run and `gh release view` back before reporting the link.
- Never hand-write or `sed`-copy a previous release's script: copies drop the safeguards (conflict abort, main-run wait, release-run check) and keep stale waits for the old release's PRs.
- `merge-when-green.sh` removes the PR's worktree only when it has no uncommitted work (it refuses otherwise and says so), so a terminal whose working directory was that worktree fails later; give later calls an explicit `workdir` in the project clone. Run every `gh`/`git` call inside the clone or with `-R`, since a bare `gh run list` elsewhere queries the wrong repository.
- When a chain stops on a failed PR, fix it and start one new chain with the remaining blocks plus the release args. When it stops after the last merge because main's push run went red on a test unrelated to the change, check the test's history (`browser-tests-and-ci.md`, "Flake or race?"); after one passing `gh run rerun <id> --failed`, run `release-prerelease.sh` alone.
- Several small PRs opened at once all add a CHANGELOG line: after the first merges, rebase the rest at once (keep both lines) instead of letting their watchers time out on a conflict.
- Report at once when a chain stops early (a failed browser test, a CHANGELOG conflict, a timed-out wait), and the link as soon as the release run finishes.

### Main must stay green

Make "Test and build" and "Browser tests" required checks on `main`, strict (a branch must be up to date), and set up new repos the same way (`gh api -X PUT repos/<o>/<r>/branches/main/protection`). Branches that each pass alone can break main together, so "merged" is reported only when main's own push run of the merge commit is green (`merge-when-green.sh` exits 2 otherwise). If main is red, fix it first and say so.

### Dependency updates (checked 2026-12-06)

A grouped Dependabot PR that fails at `npm ci` (ERESOLVE) never ran any code, so its red CI says nothing about the other bumps. Land it as your own branch: check out the group's `package.json`, pin back only the package whose new version breaks a peer range (`npm view <dependent> peerDependencies`), run `npm install`, fix config a major bump removed (TypeScript 7 drops `baseUrl` and `ignoreDeprecations`; `paths` targets must start with `./`), then run the repo's compile script (it may also type-check `tests/tsconfig.json`, which a bare `tsc -p .` skips; new required fields in `@types/chrome` break hand-built fakes), unit tests, Prettier, build and the full browser suite (UI libraries move together, and browser tests are where they break). Close the Dependabot PR with a comment pointing to yours, and close stale single-package PRs `npm ls` shows are superseded. Major bumps that need more than config go to the maintainer as a choice.

Dependabot alerts on push: read the alert (`gh api repos/<owner>/<repo>/dependabot/alerts/<n>`: package, scope, patched version) and trace it with `npm ls <package>`. A development-scope package pulled in by build tooling never reaches the shipped zip: say it doesn't affect users and let Dependabot's PR bump it once a fix exists; leaving the alert open keeps the fix visible. Runtime-scope alerts get a patch release.

## Pre-release gate

1. Pull main and check what is open: `gh pr list`. For each dependency PR look at its CI and conflicts. Leave failing or major-version bumps for after the release and say why.
2. Look for format and compatibility debt that a public release freezes:
   - Version checks on stored or sync formats compare numbers, not strings (`"v10" > "v2"` is false). Test a higher, a double-digit, a lower and a malformed version.
   - A breaking format change also breaks every artifact users hold with the old shape: setup or config codes, export files, share links. List them in the PR. Either keep accepting the old artifact (usually a small parse with defaults), or make the error say "made by an older version, create a new one on an updated device" and put the same line in the CHANGELOG; a bare "invalid code" reads as a bug. When a user holds an old artifact, convert it for them instead of only explaining.
   - A format break where the first sync replaces the server's data: an upgraded device with empty local data writes an empty root, and the old blobs become orphans the periodic sweep deletes. Say in the CHANGELOG before anyone upgrades: upgrade and sync the device with the most data first. When someone reports an empty cloud after upgrading, check the server read-only and tell them what still exists and when the sweep removes it.
   - Once users exist, the "no compatibility code" rule ends for user data. Add a rule to the repo `AGENTS.md` in the release PR: a change that existing stored or synced data would no longer read correctly needs a tested migration in the same change. Prefer additive fields.
3. Version: a beta is `0.1.0-beta.1` in `package.json`, manifest `version` `0.1.0` (stores take only `X.Y.Z[.W]`) and `version_name: "0.1.0 beta 1"` (what users see; Firefox ignores it); a final has no `version_name` or one equal to `version` (`scripts/release-prerelease.sh` writes `"0.1.0"` so the next beta bump finds the field). Write `version` explicitly in `wxt.config.ts`. `scripts/verify-release-zip.py --version` checks this in the built zip.
4. Run the full suite on the release branch: compile, unit tests, build for every target, headless browser tests, Prettier on changed files, `npm audit --omit=dev`. Merge with `scripts/merge-when-green.sh` from the main checkout.

## Publish through CI

- If the repo has no release workflow, add `.github/workflows/release.yml` in the version PR, on `push: tags: ["v*"]` with `permissions: contents: write`. It should: check the tag equals `v` + the `package.json` version; run the type check and unit tests; run `npx wxt zip -b chrome|firefox|safari` (Firefox also writes `-sources.zip`); run `gh release create "$GITHUB_REF_NAME" --title "$GITHUB_REF_NAME" --generate-notes .output/*.zip`, with `--prerelease` when the tag contains `-`. Document the flow in the repo `AGENTS.md`.
- After merging, tag the merged commit (`git tag -a vX.Y.Z`), push the tag, watch `gh run list --workflow release.yml`, then read the release back with `gh release view --json name,isPrerelease,assets`. Download the Chrome zip and run `scripts/verify-release-zip.py <zip> --version <version>`; read the context of any key hit before calling it a leak.
- Release notes are never edited by hand on GitHub. They live in `CHANGELOG.md` (an `## Unreleased` section filled by feature PRs, renamed `## <version> - <date>` in the bump PR). The workflow runs the project's `scripts/release-notes.mjs <version>` (prints that section, exits non-zero if missing) as an early check, writes it to `release-notes.md`, then `gh release create --notes-file release-notes.md --generate-notes`, so the hand-written section comes first. A unit test asserting the current version has a section makes a bump PR without notes fail CI instead of the tag's run. A first release's notes carry: a status line (supported and experimental browsers), install steps per browser, highlights, and "good to know" (own API key, where data goes, what sync was tested against, back up before turning on sync). Grep the code for every claim; notes are public text, in a plain voice.
- **Final release after betas** (`X.Y.Z-beta.N` → `X.Y.Z`): in a small notes PR, put a summary at the top of `## Unreleased` (intro line, status line, install steps with the final zip names, highlights across all betas, "good to know", links to the per-beta sections). Readers upgrading from the last final never saw the beta notes, so call out any format break from mid-betas. In the same PR grep `docs/` and `README.md` for claims the betas made untrue and drop duplicate lines in the beta sections. Merge it, then run `scripts/release-prerelease.sh <last-beta> X.Y.Z <scratch-dir> <project-dir>`; the tag has no `-`, so CI publishes a normal release and runs the store-submit step only if the store variables are set (say whether it will). Leave old beta releases in place unless asked; when asked, delete the GitHub releases only (`gh release delete <tag> -R <repo> --yes`) and keep the tags, which the CHANGELOG points to.
- Send the Chrome zip over, then clean up old preview zips, `.output/` and `.wxt/`.

### Test pre-releases while the store waits

Publish `X.Y.Z-beta.N` through the normal CI flow: in a version PR set the version (`npm version X.Y.Z-beta.N --no-git-tag-version`; update `version_name` in `wxt.config.ts` if the repo writes it) and name the CHANGELOG section; the manifest `version` stays `X.Y.Z`. Do the bump in a fresh worktree from `origin/main` after the feature PRs merged. Merge, tag, push: CI marks it a pre-release and skips the store step. If the push prints a Dependabot alert, triage it first. Each later fix batch gets its own `beta.N+1`.

### Re-releasing the same version

If a just-published version needs rebuilding: merge the change; `gh release delete vX.Y.Z --yes --cleanup-tag` and `git tag -d vX.Y.Z`; re-tag the new main and push; check the release body starts with the version's CHANGELOG section; compare file hashes to confirm the zip holds the change.

## Chrome Web Store

Use GitHub links wherever the store accepts a URL, and answer field by field.

### Listing

- **Description:** plain-text sections for what it does, main capabilities, how data is handled and how the user stays in control, ending with the GitHub link. Check every claim against code. Don't list a run of vendor or product names ("OpenAI, Gemini, ..."): review flags it as Keyword Spam in every locale. Describe the capability ("OpenAI- or Anthropic-compatible APIs and local models, with your own key"); an API-format name that tells users whether their service fits may stay. Write English first, then one file per UI locale without waiting to be asked: have a helper translate from the repo's translation glossary as natural marketing copy, then diff each file against the English (same line count, no claims added or dropped). The store title and summary come from `public/_locales`.
- **Write store texts to outlive releases**; they are pasted by hand. No version numbers, no counts or lists that grow (languages, built-in agents), no button positions, shortcuts, setting paths or engine names; describe lasting capabilities. Permission justifications by lasting purpose, not today's feature list. `PRIVACY.md` and the data-usage answer still name who receives data. Put this in the first brief: a worker rarely rereads an addendum mid-run. Copy-only store changes need no tests or compile: Prettier plus small scripted checks (character limits, same line count per locale, no version strings).
- **Dashboard access:** Google rejects sign-in from an automated browser, so the dashboard fields are the account holder's to fill. The agent's part is the API (upload, submit, `fetchStatus`) once the draft is saved. If the holder uploads and submits from the dashboard, don't upload again by API; read `fetchStatus` and watch the review mail.
- **Category** Productivity → Tools. **Homepage URL** the repo; **Support URL** the repo's `/issues`; **Official URL** None (it needs a site verified in Search Console, which a GitHub page can't be).
- **Publisher contact email** (account settings): it must be filled and verified before Submit enables. If Submit is greyed out, ask for the "Why can't I submit?" list first; an unverified contact email is the usual cause. The address is shared by every item on the account and may show publicly, so suggest a receive-only alias on the publisher's own domain; a GitHub noreply address can't receive the verification mail.
- **Privacy policy URL:** a `PRIVACY.md` at the repo root (`.../blob/main/PRIVACY.md`), written from the repo's permissions doc: no developer servers, analytics or ads; data goes only to the providers, MCP servers and sync storage the user configured; the Limited Use statement plus "not sold", "not for credit or lending", "not for unrelated purposes"; user control; children; how changes are published; contact through issues. The URL works only after the PR merges, so say so.

### Privacy practices tab

Hand it over as one paste-ready file in the order the store shows its fields:

1. A single-purpose statement.
2. One justification per permission in the shipped manifest. Read the permissions from the release zip's `manifest.json`, not the docs. The form has one box per permission, labelled `<permission> justification`, 1000 characters each, in the manifest's `permissions` order, ending with `Host permission justification`; use those labels as headings so the file pastes top to bottom. Check each justification against the code (`offscreen`, for one, may be used only for DOM parsing). `debugger`, `<all_urls>`, `nativeMessaging` and `declarativeNetRequest*` get the closest review: expect questions and offer to draft the reply.
3. **Remote code: declare it honestly.** Model-written JavaScript that runs in pages is code the extension did not bundle, so a "No" while that tool ships is a misleading declaration, and a rejection or removal is the likely result. Either answer "Yes" and describe what runs, where (a sandbox page or worker with no network and no extension APIs is the best case to describe) and that it is off by default, accepting a slower review; or ship the store build without the tool and answer "No" for that build only, keeping the tool in the GitHub build if wanted. Say plainly which one the build is.
4. **Data-usage checkboxes:** tick what the extension really sends off the device. For an AI-agent extension that is usually: authentication info (API keys go to their provider), personal communications (chat messages), web history (URLs and titles of tabs the user attached or the agent worked in), website content. Reading or capturing page content counts as handling data even with no developer server. Leave PII and user activity (monitoring clicks and keystrokes) unticked unless collected. The dashboard, the privacy policy and the code must tell the same story.
5. The three certifications, then the privacy policy URL.

"Publishing will be delayed: Broad Host Permissions" appears on submit for `<all_urls>`. It is an advisory about a manual review, not a rejection; submit anyway. Moving site access to `optional_host_permissions`, requested on first use, shortens later reviews, but it is a product change for a later version.

### Assets

- Store wants JPEG or 24-bit PNG with no alpha: screenshots 1280×800 or 640×400 (up to 5), small promo tile 440×280, marquee 1400×560, store icon 128×128 (artwork about 96 px with 16 px transparent padding).
- Render HTML or SVG with headless Chromium: `chromium --headless=new --no-sandbox --hide-scrollbars --screenshot=out.png --window-size=W,H --force-device-scale-factor=1 file://page.html`. `--default-background-color=ffffffff` gives an opaque RGB PNG, `00000000` transparent icons; verify size and colour type from the IHDR bytes (type 2 RGB, type 6 alpha). Write the HTML next to its assets and load it with `file://`: an `<img src="file://...">` inside a `data:text/html` URL is blocked. Check every render with the vision model.
- Hand over upload-ready files as files, numbered in upload order; chat apps turn images into JPEG and drop alpha, so send only a preview in chat.
- **Store screenshots:** don't crop old README images (browser chrome, other extensions, odd demo names, the old icon). Generate them with a committed script: a clean Chromium profile with the production build, storage seeded through the extension's pages, scripted answers streamed through the repo's provider fixture so the real UI renders, and for the side panel `sidepanel.html` opened as a tab and composited next to a local demo page on a 1280×800 layout. The panel tab is captured in the background, where Chromium only advances animations while capturing, so the shared click helper must work in background tabs (paint a frame before waiting). The script breaks when the UI it drives is restructured: a PR that restructures settings or the side panel reruns it (`npm run store:screenshots -- --locale en-US`) and fixes it in the same PR. Seed neutral demo names ("My provider", `assistant-large`), not vendor brands (same keyword-spam reason). Keep a set for every UI locale with the demo content translated, the generator and demo pages committed, and no absolute paths.
- **Review screenshots before handing over**, one by one at full resolution with the vision model: elements cut by the frame; reserved demo domains (`example.com`) in visible chips (use believable fictional ones); debug-looking metadata (second-precision timestamps); claims the demo page doesn't support; large empty areas; CJK text in tofu boxes (map `sans-serif` to an installed font with a `fonts.conf`). Per locale: untranslated product strings (built-in descriptions, tool-step details, provider badges), raw ids, counters without a measure word or plural, decimal separators that ignore the locale (`Intl.NumberFormat`), timestamps that follow the browser locale rather than the UI language. Those are product bugs: queue them for the next product branch, ship the current set, regenerate after the fix.
- **Delivery:** replace the older set in the hand-over folder (compare sizes with `stat`); say to switch the store's editing language and drop that folder's 5 files into Localized screenshots; the English set also goes in as the global fallback; the upload zip comes from the CI release, not a local build.

### Store review results

Review mail (approvals, rejections) goes to the Google account that owns the developer account, not to the publisher contact alias: look there (search `from chromewebstore`) before asking for a screenshot. A rejection names the violation code, the exact offending text per locale and how to rectify. Fix it in `store/listing/*.txt` for all locales in one PR; the account holder pastes it in and resubmits. Hand over complete per-locale files (whole descriptions get pasted, changed lines quoted in chat are not enough) and say where in the dashboard each goes. Record each rejection and fix (date, version, code, offending text, fix, the general rule) in the repo's store doc (`store/README.md`, "Review history").

### Resubmitting after a rejection, or uploading a newer version

- Before any upload, sweep every store-facing text against the code on main in one helper brief: `PRIVACY.md`, the privacy-tab file (each justification in the new manifest's order, the data-usage lines), `store/listing/<locale>.txt`, and screenshots made for an older UI. Betas silently make these stale.
- The listing is judged against the package under review. A description written for a newer version risks a "misleading metadata" rejection: change only the flagged lines for the old package, or upload the newer version together with its listing.
- Upload a stable version (the store shows `version_name` as is). When the store's first version is far behind main, release the current stable one and upload that.
- Diff the new zip's permissions against the version the store last saw (`scripts/verify-release-zip.py <new.zip> --previous <old.zip>`): every added permission needs its justification box. Regenerate screenshots when visible UI changed.
- Right after a dashboard submit, `fetchStatus` can return only `name`/`itemId` (no `submittedItemRevisionStatus`): the old rejected revision was replaced, but the version isn't confirmed; ask for the version shown in the dashboard and watch the review mail.
- Hand over one folder per upload (`store-<version>/`: the CI release zip, `screenshots/<locale>/`, `listing/<locale>.txt`, the privacy text, dashboard steps in order), and clear that round's leftovers afterwards.

### Automatic submission

CI can submit each final release for review with no approval step. The release workflow runs `npx wxt submit --chrome-zip .output/*-chrome.zip` after `gh release create` (`wxt submit` is publish-browser-extension, already shipped with WXT).

- It uses API v2 with a service account (v1.1 is retired), configured through `CHROME_API_VERSION=v2`, `CHROME_EXTENSION_ID`, `CHROME_PUBLISHER_ID`, `CHROME_SERVICE_ACCOUNT_CLIENT_EMAIL`, `CHROME_SERVICE_ACCOUNT_PRIVATE_KEY`. Store the IDs and email as repo variables and the key as a secret, under the names the workflow's `env:` block reads (grep `release.yml`). Guard the step with `if: !contains(github.ref_name, '-') && vars.CHROME_EXTENSION_ID != ''` so pre-releases and an unconfigured store skip it. `wxt submit --dry-run` with placeholder values should reach the auth step and fail with `ERR_OSSL_UNSUPPORTED` on the fake key.
- Only the account holder can: upload the first version by hand (creating the item and its ID); create a Cloud project with the Chrome Web Store API enabled, a service account and a JSON key; add the service account's email under the dashboard's Account page; copy the publisher ID from there. The item ID is the `Item ID:` line of any review mail; the publisher ID is only in the dashboard, so it is the one value to ask for.
- The key travels through a private file route, never chat or the repo: download with `umask 077`, check `type`, `client_email` and the PEM header, pipe it straight into `gh secret set`, keep one copy in the secrets store, delete the hand-over copy and confirm it is gone.
- Prove the key read-only before relying on it: sign an RS256 JWT (scope `https://www.googleapis.com/auth/chromewebstore`), exchange it at `oauth2.googleapis.com/token`, then `GET chromewebstore.googleapis.com/v2/publishers/<pub>/items/<id>:fetchStatus`. A 200 with `submittedItemRevisionStatus` proves key, dashboard link and both IDs, and shows the store's version.
- `CHROME_EXTENSION_ID` is the switch: the submit step runs as soon as it is set. Set it last, once the publisher ID is set too, and leave it unset while submission should wait.
- The API cannot change the description, screenshots or privacy tab; those are dashboard-only. When a new version needs listing changes: prepare texts and screenshots in the repo, paste them in the dashboard and save a draft, then upload and submit the zip, then read `fetchStatus`. Tag only after this, since the store accepts only a higher version than it has; merging a version PR does not mean tagging it.

## Safari / Mac App Store

Packaging needs no local Mac (testing does): `safari-web-extension-converter` once to make the Xcode wrapper app (commit it), then a GitHub Actions macOS job runs `xcodebuild` to sign and uploads with an App Store Connect API key (.p8, Key ID, Issuer ID as repo secrets; Team ID and Bundle ID are not secret). Deliver test builds through TestFlight. Check against the current App Review Guidelines before submitting:

- 4.4.2: claim no more site access than needed; explain `<all_urls>` in the review notes.
- 5.1.2(i): get explicit consent before sending personal data to third-party AI, tied to each provider and not to onboarding, because providers also arrive through settings, sync from another device or an upgrade that skips onboarding. Shape that works: a required checkbox in the shared add/save-provider form naming the endpoint host; `consent: { host, grantedAt }` stored as an additive provider field, valid only while `consent.host` equals the provider's current host (a changed base URL asks again; withdrawing deletes the field); one shared `providerNeedsConsent` helper (localhost, `.local`, loopback, private and link-local ranges exempt); the gate at the single function every model request resolves its endpoint through, so new features inherit it, with the UI asking first and background paths failing with a localized "needs permission" error. Update the privacy policy and store forms in the same change; Chrome and Firefox benefit too.
- 2.1: reviewers need a working model: a test key in the review notes or a no-setup built-in provider.
- 2.5.2: model-written code (a script runner, a sandbox) is a grey area; keep it to computation that doesn't change the app's features.
- 4.2: the wrapper app must not look empty.

Safari lacks CDP and most `downloads` features, so test the real feature set on a Mac first; iOS (no side panel) is not worth doing early.

## Icon design

Aim for a distinctive icon; generic robot-style icons look cheap. Draw 2-3 SVG candidates in the product's accent palette; render them on one contact sheet at 128/48/32/16 px on light and dark backgrounds and compare with the vision model. Prefer one bold glyph plus at most one small accent: outlines and small inner details turn to mush at 16 px. Export `public/icons/{16,32,48,128}.png` near full-bleed plus a padded store icon, show old vs new and the small sizes, and wait for approval before replacing the repo's icons.
