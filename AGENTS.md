# Maintaining agent-toolbox

A pack of general skills for coding agents in the Agent Skills format. Skills here are techniques any agent can use; anything about one person, one machine or one agent's habits belongs in that install's own `local.md`, never in the repo. No skill calls a command only one agent framework ships (`tests/test_framework_commands.py`).

## Layout

- `skills/<name>/SKILL.md` with the spec's frontmatter and our license (`tests/test_skills.py`). Optional `scripts/`, `references/`, `templates/`, `tests/`, every file but the tests named from `SKILL.md` (`tests/test_skills.py`; Hermes hub installs copy nothing else). A skill is installed alone by some tools, so it never reads files outside its folder; shared code is copied, not imported across skills.
- Scripts are stdlib-only where they can be. Settings come from the toolbox config file (`$AGENT_TOOLBOX_CONFIG`, else `~/.config/agent-toolbox/config.toml`), one table per skill; every key a script reads is named in its `--help` or the skill's docs (`tests/test_settings_documented.py`).
- `.claude-plugin/` makes the repo one Claude Code plugin (all skills) listed in a one-plugin marketplace.

## How it is published (checked 2026-11-24)

One layout serves every harness, since they all read the Agent Skills folder format; a marketplace-only or plugin-only layout would leave Codex, OpenCode and Hermes without a standard install, and the open format has no registry beyond the repo itself.

- Claude Code: the plugin marketplace in `.claude-plugin/` (`source: "./"`, default `skills/` scan); skills appear as `/agent-toolbox:<skill>`. Check with `claude plugin validate .`.
- Codex reads `.agents/skills` (repo, up to the repo root) and `$HOME/.agents/skills`, follows symlinked skill folders, and installs from other repos with `$skill-installer`; plain skill folders are enough, its plugin packaging is for connectors and bundles.
- OpenCode reads `~/.config/opencode/skills`, `.opencode/skills`, and for compatibility `~/.claude/skills`, `~/.agents/skills`, `.claude/skills`, `.agents/skills`.
- Hermes: `hermes skills tap add soffits/agent-toolbox` or `hermes skills install soffits/agent-toolbox/skills/<name>`, or a checkout under `skills.external_dirs` in `~/.hermes/config.yaml`.
- Other tools: `npx skills add soffits/agent-toolbox` (vercel-labs/skills).

## License

AGPL-3.0-or-later. The spec only asks for a `license` field, no harness's loader requires a permissive one, and the skills are instructions plus helper scripts run as separate processes, so the network clause asks nothing of users who run them.

## Releases

This repository is written by a release from the maintainer's working repo, one squashed commit each; CI scans the tree with gitleaks. A pull request is welcome here: it is merged there, with its author named, and comes back with the next release.

## Tests

`uv run --with pytest --with pyyaml pytest -q tests skills` (node is needed for one test); CI (`.github/workflows/ci.yml`) runs the same plus gitleaks on push and PR to main.
