#!/usr/bin/env bash
usage() {
  cat <<'EOF'
usage: merge-when-green.sh <pr> [project-dir] [worktree] [branch]

Wait for a PR's checks (about 30 minutes at most), squash-merge it with
--delete-branch and --match-head-commit set to the head the checks ran on, so a
push that lands afterwards is not merged unchecked, remove the given worktree and local branch, pull, then wait
for main's own push run of the PR's merge commit. A worktree with uncommitted
or untracked files is kept (and so is its branch) with a note, never forced.

  pr           PR number or head branch
  project-dir  the project clone to run gh and git in (default: .)
  worktree     worktree to remove after the merge (optional)
  branch       local branch to delete after the merge (optional)

Environment: CHECK=<check name> waits on that one check only, for when
another job is informational.

Exit codes: 0 merged and main's run of the merge commit is green;
1 checks failed, were cancelled or never reported, or the merge didn't happen;
2 merged but main's run is not "completed success" (report it, fix main first).
EOF
}
case "${1:-}" in -h|--help) usage; exit 0 ;; "") usage >&2; exit 2 ;; esac
set -u
pr="$1"
cd "${2:-.}"
wt="${3:-}" br="${4:-}"
export PATH="$HOME/.local/bin:$PATH"
checks() {
  if [ -n "${CHECK:-}" ]; then
    gh pr checks "$pr" 2>/dev/null | awk -F'\t' -v n="$CHECK" '$1==n{print $2}'
  else
    gh pr checks "$pr" 2>/dev/null | cut -f2
  fi | sort -u | tr '\n' ' '
}
sleep 45
for _ in $(seq 1 90); do
  state=$(checks)
  [ -n "$state" ] && ! echo "$state" | grep -q pending && break
  sleep 20
done
echo "checks${CHECK:+ ($CHECK)}: $state"
gh pr checks "$pr" 2>&1 | cut -f1,2
if [ -z "$state" ] || echo "$state" | grep -qE 'fail|cancel'; then exit 1; fi
head=$(gh pr view "$pr" --json headRefOid -q .headRefOid)
[ -n "$head" ] || exit 1
gh pr merge "$pr" --squash --delete-branch --match-head-commit "$head" 2>&1 | tail -2
sleep 3
state=$(gh pr view "$pr" --json state -q .state)
echo "$state"
[ "$state" = MERGED ] || exit 1
kept=0
if [ -n "$wt" ] && ! git worktree remove "$wt" 2>/dev/null; then
  echo "worktree $wt kept: it has uncommitted or untracked files, or is locked" >&2
  kept=1
fi
[ -n "$br" ] && [ "$kept" = 0 ] && git branch -D "$br" 2>/dev/null
git pull -q --ff-only
git log --oneline -2
sha=$(gh pr view "$pr" --json mergeCommit -q .mergeCommit.oid)
[ -n "$sha" ] || sha=$(git rev-parse HEAD)
for _ in $(seq 1 90); do
  run=$(gh run list --branch main --commit "$sha" --limit 1 --json status,conclusion -q '.[0].status+" "+.[0].conclusion')
  case "$run" in completed*) break;; esac
  sleep 20
done
echo "main ${sha:0:7}: $run"
[ "$run" = "completed success" ] || exit 2
