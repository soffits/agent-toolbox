---
name: github-workflow
description: "Use when working GitHub or Forgejo beyond the basics: merging, stacked PRs, moving a repo between forges, Actions bills, outside PRs."
license: AGPL-3.0-or-later
compatibility: "GitHub CLI (gh) signed in; fj (forgejo-cli) for Forgejo hosts; Python 3 for the workflow lint."
---

# GitHub and Forgejo workflow

Read `local.md` next to this file first when it exists: this install's accounts and identities, repos, and house rules for merging and CI. This skill holds what goes beyond the basics of the `gh` command line.

## Needs

- `gh`, signed in. For Forgejo hosts, `fj` from forgejo-contrib/forgejo-cli (not the other CLI also named `fj`).
- Python 3 for `scripts/workflow-budget-lint.py`.

## How

- Real-world usage of an API: `gh search code` matches literal code, not ideas (search `FastMCP(`, not "mcp tutorial"), with no regex. Narrow with filters, then read files through `gh api` or a shallow clone. A 401 usually means a stray `GH_TOKEN` in the environment. For library docs rather than usage, use a docs tool such as Context7's `ctx7`.
- Merging: check the PR's head, checks and base, the local branch, pending edits and anyone else writing there (two writers can't manage branches in one worktree). Then `gh pr checks <pr> --watch && gh pr merge <pr> --repo <owner/repo> --squash --match-head-commit <reviewed-sha>`, and confirm with `gh pr view <pr> --repo <owner/repo> --json state,mergeCommit,headRefOid`. Squash is the default for local (`git merge --squash`) and PR merges unless asked or the project's policy differs. Keep the old branch while anything depends on it.
- A PR to a fork or another repo gets its target set explicitly: `--repo <owner/repo> --base <branch> --head <branch>`, then `gh pr view --json baseRepository,url` before submitting.
- Outside PRs on your repos: merge the contributor's own PR so it shows as Merged on their profile; closing it and re-landing the work reads as rejection. Small fixes (rename, lint miss, rebase) go on their branch when "Allow edits by maintainers" is on, said in one review line; bigger ones go in a follow-up PR after merging theirs. Close only a PR that needs rewriting, with thanks and the reason.
- Workflows you create or touch: run `scripts/workflow-budget-lint.py` in the repo (`--help` lists the rules: job timeouts, push only on the default branch, a per-ref concurrency group that cancels in progress) and fix what it reports. Set each `timeout-minutes` a few times the job's normal run, skip what can't change the result at the trigger (`paths-ignore` for docs, unless tests read them), and add a matrix leg only where versions really behave differently.
- CI still failing after three fixes: change approach (reproduce locally, read the full job log, check the base branch and runner image) and keep going; an attempt count says nothing about whether the problem is solvable. Edit the workflow's `permissions:` block yourself where you can push. Ask the user only for a secret, a repo or org setting you can't change, or a design choice.
- Review findings: fix critical ones before pushing in your own or delegated work; on someone else's branch list them with the exact fix.

## Watch out

- Never `;` between the check watch and the merge: a merge after red CI can even tag a release. `--match-head-commit` stops a push that lands meanwhile from sneaking in.
- `gh pr create` without a target defaults to the upstream parent, so a PR meant for your fork's branch lands in someone else's repo. Briefs for a delegated agent that opens a PR name the target repo and base. A PR that went to the wrong place is closed at once with a one-line apology.
- Outside repos get one PR at a time and only what the maintainer asked for or already takes. Read CONTRIBUTING first: some projects take no outside PRs and want ideas in Discussions or issues. Post the idea with the options and the reason, and wait for the maintainers' pick; a PR would only be closed.
- Private-repo CI runs on a monthly allowance, and once it is gone every repo on the account stops getting CI until the reset. Test locally before pushing, batch commits, and never rerun a failed run before finding its cause (cancelled runs still bill).
- A run whose jobs all end within seconds with no steps and no runner is usually a billing block, not a code failure (`--log-failed` says "log not found"); read the job's check-run annotations first to be sure. On a usage page only "Billed amount" is money; "Included usage" is gross usage the free quota covers. Both: `references/billing-and-diffs.md`.
- GitHub blocks `pull_request_target` on public repositories unless an Actions policy allows it: the run ends `startup_failure` with no jobs, and the reason shows only on the run's web page. A fork that inherited such a workflow and doesn't need it gets `gh workflow disable` (the file stays, so upstream merges don't conflict); your own repo moves to `pull_request` unless the job needs a write token.
- A PR stacked on another branch: a workflow limited to `main` never runs for it, so the checks list stays empty. After the lower PR is squash-merged the upper one shows CONFLICTING and needs its own commits cherry-picked onto fresh main.
- Not looking like a bot: GitHub suspends accounts whose activity looks scripted (many repos fixed in parallel by agents, one comment posted several times in seconds), taking every repo, release and token with it, and appeals take days. On the agent's own account, and above all a person's: at most a couple of agents write to GitHub at once, bulk rounds across repos are staggered, a comment, PR or issue call is never retried in a loop (check whether it landed first), and only work that is theirs is pushed to a person's account. Commit often, push in batches: a branch goes up once when its PR is ready and again for review fixes; related small changes in one repo share one PR.

## When

- Before using `fj` or reading a Forgejo host's API, read `references/forgejo.md`.
- Before moving a repository to another forge, read `references/moving-a-repo.md`.
- Before carrying pending work past a merge, or retargeting and fixing a stacked PR, read `references/stacked-prs.md`.
- Before explaining a large diff, a usage page, or a billing block, read `references/billing-and-diffs.md`.
