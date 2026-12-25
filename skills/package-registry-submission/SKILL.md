---
name: package-registry-submission
description: "Use when submitting to WinGet, Modrinth, CurseForge, etc. Registry PRs, release jobs, validator failures, CLA."
license: AGPL-3.0-or-later
compatibility: "GitHub CLI (gh) and an account on each registry."
---

# Package registry submissions

Read `local.md` next to this file first when it exists: this install's notes, tools and accounts for this work.

## Needs

- `gh` logged in, and the account holder's registry accounts.
- The account holder's explicit OK before accepting a CLA (contributor license agreement): it binds them legally, beyond permission to submit or troubleshoot the package.

## How

1. Collect package ID, version, registry, source release, installer URLs, architectures, hashes, and any open or merged submissions. Read the live PR or package record; notification mail is only a summary. After a green build, look up the submission to confirm it exists.
2. Build once, then run a separate job per registry with the same files, version, channel, dependencies and changelog, so one can be retried without republishing another.
3. When a check is red, read the check-run output, annotations, downloadable result files, install logs and labels, then sort it:
   - Manifest problem (wrong URL, hash, architecture, scope, metadata): fix the manifest and push.
   - Package problem (install fails reproducibly, or a named detection): investigate the package.
   - Validator problem (install succeeded, no threat named, but the scanner, runner or network failed): explain what the logs show and ask for a rerun.
   - Author step (CLA, or the registry waiting on a reply): get the account holder's OK, then check the label cleared.
4. Reply to maintainers like one helping another clear a single blocker: acknowledge the rerun or review briefly; one short paragraph on what passed and what failed, with exact error codes; a misleading side diagnostic only if it could change their call; end with the exact request. After posting, check the comment and that the labels moved.
5. Done when the registry record matches the release, the CLA and author-feedback labels are clear, and any remaining wait is on maintainers or provider processing. While a submission is open, check the registry's notification mail yourself.

## Watch out

- A red release workflow may have a good build and release with a later registry, signing or notification job failed: retry only that job.
- Before retrying a registry, look up its version record and compare a hash: skip if it matches, stop if the same version or filename has different bytes.
- After an upload is accepted, keep the returned file or version ID and poll that exact record. A cached file list can stay empty for minutes; waiting beats uploading again. Download the published file and compare bytes.
- Project description text is its own job: use the registry's API, run it when the README changes, make repo-relative links absolute. Right after a write the read endpoint may return cached old text, so bypass the cache before calling it failed.
- A blocking label holds the PR even when every check passes. A resolved review thread only means the conversation ended; look for an actual approval.
- On a validator problem leave hashes alone and skip the false-positive report.
- For maintainer-suggested manifest edits, check suggested identifiers and publisher values against the real installer or its packaging config before applying them.
- Show the account holder the exact reply text first unless they already approved it: it speaks as them.
- npm trusted publishing: a new publisher entry shows "Pending validation" with a deadline about 48 hours out and turns **Expired** on the package's settings page if no CI publish uses it by then; it stays listed in `npm trust list`, and every publish through it fails with E404 on the PUT. Create or recreate it right before tagging, then tag at once (a validated entry no longer expires), and read the settings page before blaming the workflow, `id-token` or the npm version. The first CI publish also needs `repository.url` in `package.json` to match the publishing repo, or provenance fails with E422.
- `gh` reads `GH_TOKEN` itself; PowerShell `Invoke-RestMethod`, Python and `curl` need GitHub's REST headers set explicitly, a fixed `User-Agent` included. Keep the token masked in logs.

## When

- Before working a WinGet PR (reading it and its validation results, older-version PRs, ProductCode suggestions, CLA and author feedback) or when `wingetcreate` fails at submission (stale fork), read `references/winget.md`.
- Before setting up or debugging a Minecraft mod release (one tagged build to GitHub, Modrinth and CurseForge), read `references/minecraft-mod-release-automation.md`.
