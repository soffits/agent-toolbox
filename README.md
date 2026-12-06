# agent-toolbox

A set of skills for coding agents, written in the [Agent Skills](https://agentskills.io/specification) format. Each skill is a folder with a `SKILL.md` and sometimes `scripts/`, `references/` or `templates/`. None of them depends on a particular agent harness.

| Skill | For |
|---|---|
| `remote-machine-access` | Reaching another machine (ssh, tunnels, host bridges) and exposing a local endpoint |
| `desktop-browser` | Driving a desktop and a Chromium that an agent shares with a person |
| `browser-extension-development` | Building, testing and releasing WebExtensions |
| `minecraft-mod-development`, `game-development` | Minecraft mods; Godot games with a headless simulation behind them |
| `image-generation`, `audio-music`, `music-video-production`, `ai-watermark-removal` | Making and finishing media |
| `reverse-engineering`, `linux-desktop-setup`, `apple-developer-signing`, `iphone-automation`, `android-automation`, `package-registry-submission`, `github-workflow`, `model-api-testing` | Developer chores |
| `literature-review`, `x-twitter`, `phishing-investigation` | Finding, reading and checking things online |

The `compatibility` field in each `SKILL.md` says what that skill needs.

## Install

Claude Code, as a plugin:

```
claude plugin marketplace add soffits/agent-toolbox
claude plugin install agent-toolbox@soffits-toolbox
```

Codex, OpenCode, Hermes and other tools that read skill folders: copy or symlink the folders under `skills/` into the tool's skills directory, or let the [`skills`](https://github.com/vercel-labs/skills) installer do it:

```
npx skills add soffits/agent-toolbox
```

Hermes can also add the repo as a tap with `hermes skills tap add soffits/agent-toolbox`. `AGENTS.md` lists the folders each tool reads.

## Settings

Scripts that need settings read one TOML file: `$AGENT_TOOLBOX_CONFIG` if set, otherwise `~/.config/agent-toolbox/config.toml`. Each skill gets its own table (`[browser]`, `[image]`, `[naturalize]`), and the skill's docs (or the script's own `--help`) list the keys it reads. Nothing needs a config file just to start.

Anything specific to your setup (machines, accounts, house rules) can go in a `local.md` next to a skill's `SKILL.md`. The skills read it first when it's there. The repo ships none.

## Tests

```
uv run --with pytest --with pyyaml pytest -q tests
```

One test also needs Node.

## License

AGPL-3.0-or-later. See `LICENSE`.
