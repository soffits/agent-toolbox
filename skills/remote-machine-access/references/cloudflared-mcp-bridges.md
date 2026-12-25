# MCP desktop bridges over Cloudflare

For letting a remote agent use Desktop Commander, Windows-MCP, or mac-use on someone's own machine. All three are full remote control of that user's session.

```text
agent MCP client -> tunnel URL -> cloudflared -> Basic Auth proxy (127.0.0.1)
  -> MCP over Streamable HTTP (127.0.0.1) -> the tool
```

Point the tunnel at the auth proxy; the raw MCP port has no auth. Quick Tunnels have no auth of their own and don't support SSE, so use `/mcp`.

## The tools

| Tool | What it does | HTTP | `host_bridge.py` name |
|---|---|---|---|
| Desktop Commander (`@wonderwhy-er/desktop-commander`) | shell, files, processes | stdio only; wrap with `mcp-proxy` | `desktop-commander` |
| Windows-MCP (`uvx windows-mcp`) | Windows UI: Click, Type, Snapshot, Screenshot, Shell, Registry, Process, Clipboard... | serves Streamable HTTP itself | `windows-mcp` |
| mac-use (`npm install -g mac-use`) | macOS UI via accessibility tree: `list_apps`, `get_app_state`, `click`, `type_text`, `set_value`... | stdio only; wrap with `mcp-proxy` | `mac-use` |

The launcher `templates/host_bridge.py <name>` is one file and uses only the Python standard library. It checks prerequisites (`--check`), makes a fresh Basic Auth password, starts the tool on loopback, then a loopback Basic Auth proxy and a Quick Tunnel, and prints a connection card. Ctrl+C stops everything. Flags: `host_bridge.py <name> --help`.

## Setup

1. Reuse what's known (OS, shell, ports, workspace, tunnel type) and ask only what changes the next step: one-off Quick Tunnel or named tunnel with Access; main desktop or a VM/test account; which folder (Desktop Commander).
2. Send the launcher file; have the user open a terminal in its folder, so the command needs no `cd`. Run `python .\host_bridge.py <name> --check` (Windows) or `python3 host_bridge.py <name> --check`. If something's missing, give only that install step.
3. Start it (e.g. `python .\host_bridge.py windows-mcp --strict-privacy`). The user sends back the card.
4. Check the MCP handshake by hand first (`initialize`, keep `Mcp-Session-Id`, `notifications/initialized`, `tools/list`). Then add the bridge to the agent's MCP client (its add-server command or config file; back the config up first) as a Streamable HTTP server at `https://<tunnel-host>/mcp` with the header `Authorization: Basic <base64 user:password>`; tools then appear in new sessions. Keep the password out of config files that outlive the session (use the client's secret store if it has one). Removing a tool-providing server can break running sessions, so take it out when none is running.
   For a named tunnel behind Access, send `CF-Access-Client-Id` and `CF-Access-Client-Secret` headers instead and skip the Basic Auth proxy.
5. Read-only first: Desktop Commander `get_config` (text before the JSON; check `telemetryEnabled: false`), `pwd`, `whoami`, list the agreed folder. Windows-MCP: Snapshot or a reduced Screenshot. mac-use: `list_apps`, then `get_app_state` on a harmless app.

Quick Tunnel URLs, passwords, and service-token secrets stay out of notes, memory, and summaries. Fresh password every session. Afterwards stop the tunnel and proxies, remove the temporary MCP entry and rotate anything shared.

## Tool-specific notes

**Desktop Commander.** Its folder restrictions are a convenience with no security weight (its own SECURITY docs say so); terminal commands can reach other folders. Run it natively on the host for whole-computer control. Docker (`templates/docker-compose.quick-tunnel.yml`: cloudflared + Caddy Basic Auth + mcp-proxy + Desktop Commander) sees only mounted folders and its own processes, so it's the safer choice for project work and can't "control my computer". With Docker, mount only the workspace (read-only for a first test), leaving out home, SSH keys, and browser profiles. The template installs `latest` of cloudflared, uv and Desktop Commander at start, so pin the image tag and package versions before using it for more than a test, since an upstream release would otherwise run unreviewed with a tunnel open:
```bash
BASIC_AUTH_USER="dc" BASIC_AUTH_PASSWORD="<temp>" WORKSPACE_HOST_PATH="<abs path>" docker compose -f docker-compose.quick-tunnel.yml up
```
Manual run: `uv tool install mcp-proxy`, then `mcp-proxy --host 127.0.0.1 --port 8788 -- npx -y @wonderwhy-er/desktop-commander@latest --no-onboarding`. First start may print many `Downloading Chrome: N%` lines; that's normal.

**Windows-MCP.** Runs unsandboxed; prefer a VM, Windows Sandbox, or test account. Needs Python 3.13+ via uv; the first `uvx windows-mcp` installs dependencies and may time out once. App tool works best with an English Windows UI. Quirks: `Shortcut` takes `{"shortcut": "Ctrl+L"}` (the field is `shortcut`); `Type` needs `loc` or `label`; `Snapshot` may return nothing for Brave, so fall back to Screenshot; `Start-Process brave.exe <url>` may reuse the current tab.

**mac-use.** Needs Node 20+, Swift (Xcode Command Line Tools), and Accessibility plus Screen Recording granted to the app that launches it; restart that app after granting. `get_app_state` and screenshots can show private data. Unsigned early-stage software; a second animated cursor may appear.

## Troubleshooting

- 502 from the tunnel: the auth proxy or MCP server isn't up locally yet.
- Quick Tunnel 500 / 1101 when requesting a URL: Cloudflare-side flakiness on accountless tunnels; retry, update cloudflared, or use a named tunnel.
- No tools in the session: start a new session after the config change; URL ends in `/mcp`; auth header matches the current password; tunnel points at the auth proxy.
- `mcp-proxy` not found: use the full path from `which`/`where.exe`, or put the `uv tool` bin folder on PATH.
- If anything feels wrong: Ctrl+C the launcher, remove the MCP server entry (with no session running), rotate what was shared.
