# Minecraft mod release automation

For a tagged Minecraft mod release that creates a GitHub Release and publishes the same JAR to Modrinth and CurseForge.

## Before designing

Read the repo guidance, build workflow, Gradle properties, mod metadata, and existing tags. Pin down: tag format (annotated?), Minecraft / loader / Java / mod versions, the one release JAR (no dev, source, or Javadoc jars), dependency project IDs on each platform (from the live records; display names mislead), existing project IDs, variables, and secret names, and where the changelog comes from.

Use one maintained cross-platform publisher action if it covers every field you need. Pin it and the setup / checkout / artifact actions to full commit SHAs with a version comment.

## Job layout

1. Build: `contents: read`, checkout with `persist-credentials: false`, validate the tag, build, write checksum and changelog, upload one short-lived bundle.
2. GitHub Release: `contents: write`, download the bundle, create or verify the release. The build job never gets the write token.
3. One publisher job per platform, depending on the bundle and the finished GitHub Release, so each can be retried alone.
4. README sync as its own workflow (README changes + manual dispatch), so description retries can't touch files.

## Tag check

For annotated tags, before building:

```bash
tag_ref="refs/tags/${GITHUB_REF_NAME}"
git cat-file -e "${tag_ref}^{tag}"
test "$(git rev-parse "${tag_ref}^{commit}")" = "${GITHUB_SHA}"
test "$(git rev-parse HEAD)" = "${GITHUB_SHA}"
```

A publisher's `--verify-tag` usually only checks that the tag exists.

## Safe reruns

Comparing hashes on rerun needs a reproducible build:

```groovy
tasks.withType(AbstractArchiveTask).configureEach {
    preserveFileTimestamps = false
    reproducibleFileOrder = true
}
```

Prove it with two separate clean builds. On each rerun check the live remote file rather than an earlier status note: skip if version and hash match, fail if the same version has different bytes. Upload once per attempt, because a timed-out upload may have succeeded; retry only the read-only checks.

If an earlier attempt left a draft GitHub Release: check title, channel, and draft state, upload missing assets, compare existing ones byte for byte, stop on any conflict, and publish only when all match. Tell a real 404 apart from auth or network errors before creating a new release.

## Same metadata everywhere

Same file, version, title, loader, Minecraft and Java versions, channel, dependencies, and one changelog file generated into the bundle. If the version scheme is strict, derive `alpha` / `beta` / release from it instead of the publisher's guess.

README sync: use the platform's project API with the token read from an env secret inside the client, the full README JSON-encoded, and absolute URLs for images and links. If a platform has no API for it, list it as a manual step; CI uses no browser automation.

## Credentials

Project IDs go in repo variables, tokens in repo secrets. The account holder enters tokens in the secret UI themselves. The Modrinth PAT needs only **Create versions** and **Write projects**. CurseForge uploads use the author upload API token from the author portal; the Core API key is a different thing and won't work.

## Before the PR and the first tag

Run the real build with CI's Java and Gradle, two clean-build hash comparisons, `actionlint` with ShellCheck on changed workflows, an independent review of permissions, secrets, job dependencies, and rerun paths, and check the commit author. A green normal build never exercises tag publishing.

Merge the workflow to the default branch before the first tag. A tag run uses the workflow in the tagged commit, so re-pushing an old tag can't test new automation. Tag the merged commit, check the tag object locally, push once.

Then check each platform's live record:

- GitHub: right tag, title, channel, `isDraft=false`; download the JAR and checksum and verify.
- Modrinth: the exact version-number endpoint: listed status, loader, game version, environment, release type, dependency IDs, changelog, filename, size, hash. The project description may come back stale from a CDN right after a PATCH.
- CurseForge: keep the returned file ID. Processing can take minutes, during which the file endpoint returns `data: null` and the project list shows nothing. Poll the file-ID endpoint, then check the fields and compare the downloaded file's hash with the GitHub asset. Until then, report it as pending.

If a platform can't show the changelog back, say only the upload input was checked.
