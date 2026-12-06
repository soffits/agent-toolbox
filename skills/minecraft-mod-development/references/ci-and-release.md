# CI and releases for a multi-loader mod

## CI

- Run only what a change can affect. A first job with `dorny/paths-filter` sorts changed paths into shared (`common/`, build files, Gradle wrapper, workflows), `fabric/` and `neoforge/`, and emits the loader list as JSON for the test matrix (`fromJSON`); a loader-only change tests that loader, shared changes test both. Docs-only changes are skipped at the trigger with `paths-ignore: ['docs/**', '**/*.md', 'LICENSE']` on `push` and `pull_request`, so no run appears at all (a filter job alone still starts a run per push).
- Skip the client GameTest by default: it cost about 4 minutes a run and only produced pictures, and a person checking screens in a real game finds more. (If one is wanted anyway: a stock Ubuntu runner needs Mesa, `mesa-vulkan-drivers libgl1-mesa-dri xvfb`, or it hangs at render backend creation.)
- Add a `concurrency` group per workflow and branch with `cancel-in-progress: true`, so a newer push cancels the older run.
- Don't spend CI minutes on runs nobody reads or on the same check twice: each check lives at the cheapest level that can see it (JUnit without a world, a server GameTest only when it needs the server), extend an existing test before adding one, and don't assert the same thing on both loaders when only registration differs. Put these rules in the repo's `AGENTS.md` so other agents follow them.
- Give every GameTest job and its Gradle step `timeout-minutes` (about 15). When a CI run is much longer than the loaders' server jobs, open the job log yourself (`gh run view <id> --log --job <job id>`, strip ANSI); an agent blocked in `gh run watch` looks busy, not stuck.
- Triggers: `push` to `main`, `pull_request`, `workflow_dispatch`; not every branch push. Agents commit locally, push once when the task is done and open a PR, so a run of small pushes doesn't queue a run each, and don't wait on a run: keep working and check the result later. One release is one branch and one PR; no stacked PRs per feature. On a PR GitHub judges `paths-ignore` against the whole PR's diff, so a docs-only push to a code PR still runs: push docs with the next code batch.
- Play-test builds of an unmerged release come from the agent building locally (`./gradlew :fabric:build :neoforge:build`, hand over the jar paths), never from CI artifacts: artifact storage counts against a private repo's quota. Keep only the newest run's artifacts: a final `prune-artifacts` job (`needs` the test jobs, `if: always()`, `permissions: actions: write`) deletes every artifact whose `workflow_run.id` isn't the current run via `gh api repos/$GITHUB_REPOSITORY/actions/artifacts`; set this up in a new mod's first workflow and delete the old ones once by hand.
- Dependabot reads versions in build files but not the loader/MC versions kept in `gradle.properties`; those move by hand with each port.

## Releasing a version (CI green on the squash-merged main)

Releases come from tags. The repo has `.github/workflows/release.yml`: on tag `v<x.y.z>` it checks the tag against `version` in `gradle.properties`, builds both loaders without rerunning tests (the tagged commit must already be green in Build on main) and publishes both jars with that version's `CHANGELOG.md` section (English only) as the description, pre-release below 1.0.

1. Move `## [Unreleased]` under `## [x.y.z] - date` and bump `version`. Briefs ask agents to write the release notes into `CHANGELOG.md`, never a separate notes file.
2. Before squashing, grep the branch diff for agent working notes (`docs/progress/`, personal names, local paths, internal correction wording) and move them out of the repo: they are not for outside readers.
3. Squash the branch, not merge: `git merge --squash origin/<branch>` on main, with a Conventional Commit subject (`feat: <summary> (vX.Y.Z)`), and confirm `git diff origin/<branch> main` is empty.
4. Wait for Build green on main, push the tag with `git push origin refs/tags/vX.Y.Z` (the version branch has the same name, so a bare `vX.Y.Z` is ambiguous), then read the release's asset list back.
5. Delete the version's worktrees and branches, local and remote: first check each is an ancestor of the release with `git merge-base --is-ancestor`, and cherry-pick any real fix left only on a side branch. Delete its follow-up task and note the release URL in the project notes.
6. With the release, send the "what to try" summary plus one real sample of generated content (a generated text from a server dump, in the reader's language) so players can judge the content before installing; say plainly which screens and paths no one has seen in a real client.

Release automation to GitHub, Modrinth and CurseForge: `package-registry-submission/references/minecraft-mod-release-automation.md`.
