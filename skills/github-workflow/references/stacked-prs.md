# Follow-up work and stacked PRs

## Carrying pending work past a merge

After a stage merges, move uncommitted follow-up work onto the new base:

1. `git fetch origin`, then `git diff --quiet HEAD origin/<base> --` and `git merge-base --is-ancestor HEAD origin/<base>`.
2. If both pass, `git switch -c <follow-up-branch>` and `git merge --ff-only origin/<base>` carry the pending edits over. If either fails, stop and plan a rebase: this recipe can't handle squash merges or changed base files.
3. Open the follow-up as a separate PR with explicit `--base` and `--head`, and check its head SHA and diff before calling it ready.

## CI on stacked PRs

- Before basing a PR on another branch, read the workflow's branch filters. A workflow limited to `main` never runs for it, and then the checks list is empty.
- After the lower PR merges, retarget the upper one with `gh pr edit <pr> --repo <owner/repo> --base main`. If the lower PR was squash-merged, the upper one then shows CONFLICTING, because its branch still carries the lower PR's original commits. Fix it this way:
  1. Cherry-pick only its own commits (`git rev-list --reverse <lower-branch>..<upper-branch>`) onto fresh `origin/main`.
  2. Check `git diff <old-upper-branch> HEAD` covers only what the lower PR changed.
  3. Force-push, and wait for CI on the new head before merging.
- Retargeting emits an `edited` event, which default `pull_request` workflows ignore. If no run starts, `gh pr close <pr>` then `gh pr reopen <pr>` triggers it without touching code; confirm it ends OPEN. Then check with `gh run list --branch <head-branch> --json databaseId,headSha,event,status,conclusion` and `gh pr checks <pr> --watch` that the run is for the reviewed head.
