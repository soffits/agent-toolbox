#!/usr/bin/env bash
usage() {
  cat <<'EOF'
usage: merge-chain.sh <project-dir> <spec-file> [<old> <new> <scratch-dir>]

Merge finished branches one after another, in spec order. For each block:
rebase its worktree onto origin/main (a conflict only in CHANGELOG.md is
resolved by keeping both sides with resolve-changelog.py; any other conflict
aborts the rebase and stops the chain), force-push, reuse the branch's open PR
or create one, then merge-when-green.sh with the worktree and branch, so the
worktree is removed. Stops at the first failure. With the three release
arguments it then runs release-prerelease.sh <old> <new> <scratch-dir>, waits
for the release.yml run and prints the release URL and asset names. Prints
ALL-DONE at the end; writes <spec-file>.jsonl next to the spec.

Spec file: blocks separated by a line holding only "===", fields inside a
block separated by a line holding only "---", in this order: worktree path,
branch, PR title, PR body (the body may span lines). Example:

  /path/to/worktrees/fix-a
  ---
  fix/a
  ---
  fix: first change
  ---
  Body of the first PR.
  ===
  /path/to/worktrees/feat-b
  ---
  feat/b
  ---
  feat: second change
  ---
  Body of the second PR.
EOF
}
case "${1:-}" in -h|--help) usage; exit 0 ;; esac
[ $# -eq 2 ] || [ $# -eq 5 ] || { usage >&2; exit 2; }
set -u
repo="$1"; spec="$2"
export PATH="$HOME/.local/bin:$PATH"
here=$(cd "$(dirname "$0")" && pwd)
field() { python3 -c 'import sys,json;print(json.loads(sys.argv[1])[int(sys.argv[2])])' "$1" "$2"; }
python3 - "$spec" > "$spec.jsonl" <<'EOF' || exit 1
import sys, json
for b in open(sys.argv[1]).read().split("\n===\n"):
    if not b.strip():
        continue
    wt, br, title, body = (b.strip("\n").split("\n---\n") + [""] * 4)[:4]
    print(json.dumps([wt.strip(), br.strip(), title.strip(), body.strip()]))
EOF
while IFS= read -r line; do
  wt=$(field "$line" 0); br=$(field "$line" 1)
  title=$(field "$line" 2); body=$(field "$line" 3)
  echo "== $br"
  ( cd "$wt" && git fetch -q && { git rebase -q origin/main ||
      while git status | grep -q "rebase in progress"; do
        left=$(git diff --name-only --diff-filter=U)
        if [ -n "$left" ]; then
          [ "$left" = CHANGELOG.md ] || exit 1
          python3 "$here/resolve-changelog.py" CHANGELOG.md && git add CHANGELOG.md
        fi
        GIT_EDITOR=true git rebase --continue >/dev/null 2>&1 ||
          [ -n "$(git diff --name-only --diff-filter=U)" ] || exit 1
      done; } && ! grep -q '^<<<<<<<' CHANGELOG.md 2>/dev/null ) || {
    echo "REBASE CONFLICT on $br:"; git -C "$wt" diff --name-only --diff-filter=U
    git -C "$wt" rebase --abort 2>/dev/null; exit 1; }
  git -C "$wt" push -q -f -u origin "$br" 2>&1 | grep -v '^remote:'
  n=$(cd "$repo" && gh pr list --head "$br" --json number -q '.[0].number')
  [ -z "$n" ] && n=$(cd "$repo" && gh pr create --base main --head "$br" --title "$title" --body "$body" | grep -o '[0-9]*$')
  [ -n "$n" ] || { echo "no PR for $br"; exit 1; }
  echo "PR $n"
  bash "$here/merge-when-green.sh" "$n" "$repo" "$wt" "$br" || { echo "merge of $br failed"; exit 1; }
done < "$spec.jsonl"
if [ $# -ge 5 ]; then
  bash "$here/release-prerelease.sh" "$3" "$4" "$5" "$repo" || exit 1
  sleep 60
  cd "$repo" && for _ in $(seq 1 30); do
    st=$(gh run list --workflow release.yml --limit 1 --json status,conclusion -q '.[0].status+" "+.[0].conclusion')
    case "$st" in completed*) break;; esac; sleep 20; done
  echo "release run: $st"
  gh release view "v$4" --json url,assets -q '.url, (.assets[].name)'
fi
echo ALL-DONE
