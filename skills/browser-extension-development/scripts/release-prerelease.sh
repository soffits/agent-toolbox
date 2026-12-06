#!/usr/bin/env bash
usage() {
  cat <<'EOF'
usage: release-prerelease.sh <old> <new> <scratch-dir> [project-dir]

Bump a WXT extension from version <old> to <new> and tag it, unattended:
  1. fetch, then add worktree <scratch-dir>/release-<new> on branch
     chore/release-<new> from origin/main (an old one there is deleted);
  2. stop unless package.json is at <old>; `npm version <new>`; update
     version_name in wxt.config.ts if it has one ("0.2.0-beta.3" is written
     as "0.2.0 beta 3");
  3. move the notes under "## Unreleased" in CHANGELOG.md into
     "## <new> - <today>" (stops if that section is missing or empty);
  4. commit, push, open the PR and run merge-when-green.sh on it; a failed
     check gets one `gh run rerun --failed` before it gives up;
  5. remove the worktree (kept, with a note, if it has uncommitted work), pull,
     tag v<new> at the bump PR's own merge commit and push the tag.
It stops at the tag: CI publishes the release, so read the release run and
`gh release view v<new>` back before reporting the link. Works for final
versions too (a tag without "-" is a normal release).

  project-dir  the project clone (default: .)
EOF
}
case "${1:-}" in -h|--help) usage; exit 0 ;; esac
[ $# -ge 3 ] || { usage >&2; exit 2; }
set -eu
old="$1"; new="$2"; scratch="${3:?scratch-dir must not be empty}"; repo="${4:-.}"
export PATH="$HOME/.local/bin:$PATH"
here=$(cd "$(dirname "$0")" && pwd)
name_of() { echo "$1" | sed -E 's/^([0-9.]+)-([a-z]+)\.([0-9]+)$/\1 \2 \3/'; }
cd "$repo"
git fetch -q -p
branch="chore/release-$new"
wt="$scratch/release-$new"
rm -rf "${wt:?}"
git worktree add -q "$wt" -b "$branch" origin/main
(
  cd "$wt"
  grep -q "\"version\": \"$old\"" package.json || { echo "package.json is not at $old"; exit 1; }
  npm version "$new" --no-git-tag-version --ignore-scripts >/dev/null
  if grep -q 'version_name:' wxt.config.ts; then
    sed -i "s/version_name: \"$(name_of "$old")\"/version_name: \"$(name_of "$new")\"/" wxt.config.ts
  fi
  if [ -f CHANGELOG.md ]; then
    python3 - "$new" "$(date +%F)" <<'EOF'
import sys, re
new, day = sys.argv[1], sys.argv[2]
text = open("CHANGELOG.md").read()
m = re.search(r"^## Unreleased\n(.*?)(?=^## |\Z)", text, re.M | re.S)
if not m or not m.group(1).strip():
    sys.exit("CHANGELOG.md: '## Unreleased' is missing or empty; write the notes first")
text = text[:m.start()] + f"## Unreleased\n\n## {new} - {day}\n" + m.group(1) + text[m.end():]
open("CHANGELOG.md", "w").write(text)
EOF
  fi
  git diff --stat
  git commit -qam "chore(release): $new"
  git push -q -u origin "$branch"
  gh pr create --base main --title "chore(release): $new" --body "Version $new."
)
pr=$(gh pr list --head "$branch" --json number -q '.[0].number')
[ -n "$pr" ] || { echo "no PR found for $branch"; exit 1; }
if ! bash "$here/merge-when-green.sh" "$pr" .; then
  [ "$(gh pr view "$pr" --json state -q .state)" = OPEN ] || exit 1
  run=$(gh run list --branch "$branch" --json databaseId,conclusion -q '[.[]|select(.conclusion=="failure")][0].databaseId')
  [ -n "$run" ] || exit 1
  echo "bump PR check failed; rerunning failed jobs of run $run once"
  gh run rerun "$run" --failed
  bash "$here/merge-when-green.sh" "$pr" .
fi
git worktree remove "$wt" 2>/dev/null || echo "worktree $wt kept: it has uncommitted or untracked files"
git worktree prune
git pull -q --ff-only
commit=$(gh pr view "$pr" --json mergeCommit -q .mergeCommit.oid)
[ -n "$commit" ] || { echo "no merge commit recorded for PR $pr"; exit 1; }
git tag -a "v$new" "$commit" -m "v$new"
git push -q origin "v$new"
echo "tagged v$new at $commit"
