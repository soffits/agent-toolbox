# Microsoft WinGet submissions

For a `microsoft/winget-pkgs` PR blocked by CLA, author feedback, installer scanning, or installation validation, and for `wingetcreate` failing at submission.

## Read the PR

```bash
gh pr view <PR> --repo microsoft/winget-pkgs \
  --json state,labels,headRefOid,mergeStateStatus,statusCheckRollup,comments
gh api repos/microsoft/winget-pkgs/issues/<PR>/events --paginate
SHA=$(gh pr view <PR> --repo microsoft/winget-pkgs --json headRefOid --jq .headRefOid)
gh api repos/microsoft/winget-pkgs/commits/$SHA/check-runs --paginate
```

Labels, checks, and comments update at different times, so read each. Read each check's `output.text` as well as its conclusion.

Stages: `07. Installers Scan` (static analysis), `08. Installation Validation` (installs and runs on Microsoft's machines), `10. Validation Completed` (sums up, links results).

## Get the validation results

The `10. Validation Completed` output has an `ArtifactDownloadUrl` (usually `https://cdn.winget.microsoft.com/artifacts/<operation-id>-artifacts.zip`). Download it and read:

- `ValidationResult/<package>/<version>/InstallationVerification_Result.json`: `TestPlansResults` says which test actually failed; `AnalysisResults` are supporting notes. An `ExeRunInfo` failure there may be a side note rather than the failing test.
- `ValidationResult/<package>/<version>/InstallerScan_Result.json`
- `InstallationVerificationLogs/*Log_InstallationClient*.txt`, `*MpCmdRunupdate.log`, `*MpCmdRunanalysis.log`

`Validation-Defender-Error` can mean Defender failed to update or scan, with no malware found. A known validator-side failure:

```text
Package Installed Successfully.
Signature Update failed
Another scan already in progress, cannot start scan
```

With no threat named, keep URLs and hashes as they are and ask for a rerun instead of filing a false-positive report.

If the validator runs an internal helper exe bare, it can fail without the arguments the app normally passes; compare the app's real launch with the validator's run before calling it a startup bug. For a patched community build, a failure in code no patch touches comes from upstream; say the official binary fails too only with its own validation result.

## Older-version PRs

If newer versions of the same `PackageIdentifier` were merged while an older-version PR is open, Catalog Content Verification may compare it with the latest published version. A `Manifest-Metadata-Consistency` label plus a bot message naming a missing property means: fetch the named version's manifests, add the property with a value true for the older release, and push.

```bash
gh api repos/microsoft/winget-pkgs/contents/manifests/<publisher-path>/<package>/<version> \
  --jq '.[] | {name,path,download_url}'
```

Keep the older release's own URLs, hashes, and dates. Keep an older-version PR open after a newer one ships; WinGet keeps several versions.

## ProductCode and AppsAndFeaturesEntries suggestions

Check the proposed code and publisher against the installer's Add/Remove Programs entry or that version's packaging config. A community build may list a different `Publisher` in package metadata than the one its installer writes; matching the installer is what lets WinGet recognize an existing install. Leave URLs and hashes alone.

## CLA and author feedback

The `Needs-CLA` label is what blocks, even when the `license/cla` check is green. With the account holder's OK (see Needs in SKILL.md), comment exactly:

```text
@microsoft-github-policy-service agree
```

then poll until `Needs-CLA` is gone. For `Needs-Author-Feedback`, post an approved reply (URLs and hashes checked, static scan passed, install succeeded per architecture, exact Defender errors, no threat ID, request a rerun) and check the label cleared. `Needs-Attention` means it's waiting on Microsoft maintainers.

## Stale fork at submission

`wingetcreate` submits from a fork owned by the token's account. If manifests generate and validate but it fails at "Submitting pull request for manifest" with a fork-sync or create-reference error, the fork is stale and nothing needs rebuilding. Both wingetcreate and `gh repo sync` use `POST /merge-upstream`, so retrying that after a 422 fails the same way. Fast-forward the fork's branch instead:

```bash
OWNER=$(gh api user --jq .login)
gh repo view "$OWNER/winget-pkgs" --json defaultBranchRef,isFork,parent,url   # 404 = no fork yet; fine, wingetcreate creates it
FORK_BRANCH=$(gh api "repos/$OWNER/winget-pkgs" --jq .default_branch)
UPSTREAM_BRANCH=$(gh api "repos/$OWNER/winget-pkgs" --jq .parent.default_branch)
# upstream is the head here, so behind_by must be 0 (fork has no commits of its own)
gh api "repos/$OWNER/winget-pkgs/compare/$FORK_BRANCH...microsoft:$UPSTREAM_BRANCH" --jq '{status,ahead_by,behind_by}'

UPSTREAM_SHA=$(gh api "repos/microsoft/winget-pkgs/git/ref/heads/$UPSTREAM_BRANCH" --jq .object.sha)
gh api --method PATCH "repos/$OWNER/winget-pkgs/git/refs/heads/$FORK_BRANCH" \
  -f sha="$UPSTREAM_SHA" -F force=false
test "$(gh api "repos/$OWNER/winget-pkgs/git/ref/heads/$FORK_BRANCH" --jq .object.sha)" = "$UPSTREAM_SHA"
```

Singular `git/ref/` reads; plural `git/refs/` updates. `force=false` makes a diverged fork fail instead of being overwritten. Keep the fork; never delete or force-reset it. In scheduled automation, do this only once a new PR is actually needed, then retry only the submission step and check the PR exists in `microsoft/winget-pkgs`.
