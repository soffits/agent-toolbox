---
name: browser-extension-development
description: "Use when building, fixing, testing or releasing a browser extension (WebExtensions)."
license: AGPL-3.0-or-later
compatibility: "Node.js, Python 3, Chrome for Testing or Chromium, and the GitHub CLI (gh) for the release scripts."
---

# Browser extension development

Read `local.md` next to this file first when it exists: this install's extension projects, accounts, how files reach a tester, the tester's language, and project-specific references.

Hand a tester a build, fix what they report, release, and reproduce extension UI bugs in real Chromium.

## Needs

- Node.js, Python 3, Chrome for Testing or Chromium, `gh`.
- The project's notes for the repo, branch and open PRs, and its local clone.

## How

Test build:

1. Build from current main, or from the fix branch under test. Old zips are from older commits.
2. `scripts/make-test-zip.py <clone>` refuses a dirty tree, a HEAD behind its upstream or a build older than HEAD, then writes the SHA-named zip and prints its entry count, manifest fields and SHA256.
3. Send the zip itself with the message that announces the build or PR: commit, size, SHA256, install steps (`chrome://extensions` → Developer mode → Load unpacked on the extracted folder), and any breaking change in that range (say, dropped support for old stored data: test in a clean profile).
4. Say what was and wasn't re-tested. Put what automation can't reach (a system notification click, real model quality, real voices, a real site) in a short numbered "please try" list. If a change only shows under some settings, state that condition starting from the defaults.
5. After a merge keep only the newest zip: archive what is worth keeping, delete superseded zips, probes, temporary profiles in `.output/` and the `.wxt/` cache.

Testing session (reports come one by one): one fix branch from main, one commit per fix, a new SHA-named zip after each, one squash-merged PR at the end. Reproduce each bug in real Chromium first; after the fix re-run the probe, type check, unit tests, browser tests and Prettier on changed files.

Reproducing a UI bug (a vision model's reading of a screenshot is only a hint): use the production build (dev mode behaves differently) in a clean temporary profile, with a throwaway probe under `.output/` that reuses the repo's Chromium launcher, measures in the page, and shows the bug before the fix and not after. Fix the pattern in shared CSS or components, proven by a browser test that fails on the old build.

Release: CI publishes from a `v*` tag (`.github/workflows/release.yml`); never upload by hand. Flow: version PR (bump plus CHANGELOG section) → merge → tag → CI release. The release title is the tag alone; the notes are the `CHANGELOG.md` section, to which each feature PR adds a user-facing line checked against the code. Testers download from GitHub. Merge and release only with the skill scripts, as background jobs: `scripts/merge-when-green.sh`, `scripts/release-prerelease.sh`, `scripts/merge-chain.sh` (with `scripts/resolve-changelog.py`). Other scripts: `scripts/verify-release-zip.py` checks a release zip, `scripts/locale-audit.mts` audits every locale, `scripts/focus-ring-clip-check.js` finds clipped focus rings (run it in the page, see `references/css-and-ui-bugs.md`). The scripts are executable; run `scripts/locale-audit.mts` with `node`. Each except the focus-ring snippet has `--help`.

## Watch out

- Run the skill's scripts from here: scratch copies drop their safeguards (conflict abort, main-run wait, release-run check).
- Read before asking: ask the vision model for every state cue in a tester's screenshot and crop and zoom yourself. Asking what the image already shows wastes their time, and a wrong guess sends a whole job after the wrong problem.
- Check the code before agreeing with a tester's proposed fix, a forwarded critique, or "it turned on by itself": the default may be right and a bug overriding it.
- No per-site or per-vendor code, including in proposals (a hostname check, a site's class names, an adapter for one player, guessing from model names): look for a general signal first, or present the trade-off as a choice.
- Nothing leaves the browser without the user setting it up: a feature that would send content to a third party is done locally instead.
- In-page UI that must stay private from the page needs more than a closed shadow root (`references/in-page-selection-toolbar.md`, "The page is the attacker").
- Big structural changes (a new sync format, a migration, every device upgrading together) are proposals: give the measured cost and the plan, then wait.

## When

- Before designing, proposing or reviewing a feature, setting or new surface, read `references/product-design.md`.
- When a tester reports issues one by one, or a running job needs a correction or an unrelated request comes in, read `references/test-sessions.md`.
- Before changing labels, wording or locale strings, read `references/ui-text.md`; for a full pass over every locale, `references/localization-review.md`.
- Before fixing a CSS or UI bug (clipped rings, corners, hover, tooltips, stale state, UI drawn on web pages), read `references/css-and-ui-bugs.md`.
- Before touching browser tests or CI, or when a check fails or flakes, read `references/browser-tests-and-ci.md`.
- Before merging, releasing, bumping versions, handling Dependabot, or anything with the Chrome Web Store or icons, read `references/release-and-store.md`.
- Before building or reviewing a selection toolbar and its security, read `references/in-page-selection-toolbar.md`.
- Before CSS rewrites, themes, palettes, holiday decorations or a code-cleanliness audit, read `references/visual-overhaul.md`.
