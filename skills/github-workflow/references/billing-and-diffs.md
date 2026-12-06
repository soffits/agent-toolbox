# Explaining a big diff, an Actions usage page, a billing block

## A big diff

Take totals from `gh pr view <pr> --repo <owner/repo> --json headRefOid,additions,deletions,files`. Group files in code into production source, tests, lockfiles and other, and check the groups add up to GitHub's totals. Report additions, deletions and net separately, and label unpublished local numbers as provisional. A migration can delete thousands of source lines while adding dependency bytes, so name the measure (source lines, unpacked bytes, minified JS, gzip) and show both source and shipped size.

## An Actions usage or billing page

When someone pastes a "Usage by repository" figure and asks why it is so high:

1. Read the label first. "Included usage" / "Included usage discounts" is gross usage covered by the free quota and discounts; only the "Billed amount" column is money. Say which one was pasted.
2. Check each repo's visibility (`gh repo view <owner>/<repo> --json visibility`). Standard runners on public repos are free but still listed at gross price, then discounted, so they inflate the page without costing anything.
3. For private repos, measure minutes per runner OS from the jobs API: list runs this month (`gh api "repos/<o>/<r>/actions/runs?created=>=<YYYY-MM-01>&per_page=100"`), then per run `gh api repos/<o>/<r>/actions/runs/<id>/jobs` and sum `completed_at - started_at` by `labels`. Multiply by the current per-minute rates from GitHub's "Actions runner pricing" doc (look them up; macOS costs about 10x Linux), and check the sum lands near the page's figure.
4. Name the driver (usually a macOS or Windows leg of a matrix on every push) and when the runs happened, and suggest the cheap fix (Linux-only on push, other OSes at release). Offer to open the PR that makes that change.

The billing usage REST endpoint needs the `user` token scope, which a default `gh` login doesn't hold; the jobs-API estimate is enough, and adding the scope is the account holder's call. A failed GitHub payment charges only what is actually subscribed (Sponsors, paid plans); check the payment-receipt mails to see what that is before explaining the impact.

## A run that never started

A run whose jobs all end within seconds with no steps and no runner wasn't a code failure; `--log-failed` returns "log not found". Read the job's check-run annotations (`gh api repos/<o>/<r>/actions/runs/<id>/jobs --jq '.jobs[].id'`, then `gh api repos/<o>/<r>/check-runs/<job id>/annotations --jq '.[].message'`). A billing block on private repos says "recent account payments have failed or your spending limit needs to be increased", the same words whether the payment failed or the account just used its free minutes.

Before reporting anything, find which account owns the blocked repos, whether that account has a payment method, its month's private-repo minutes against the included quota, and what its holder already did (a payment, a support ticket). If it's the agent's own account, fix it there (cut the minutes, or wait for the reset); only a block on someone else's account needs their Billing & plans page. Meanwhile build what's needed another way (for example cross-compiling Windows binaries locally).
