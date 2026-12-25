---
name: remote-machine-access
description: "Use when reaching another machine or exposing a local endpoint."
license: AGPL-3.0-or-later
compatibility: "ssh; the tether client (github.com/soffits/agent-tether) and, per route, Tailscale, EasyTier or cloudflared. Python 3.11+ for the host-bridge templates."
---

# Remote machine access

Read `local.md` next to this file first when it exists: this install's machines, tunnels, routers, accounts and per-machine rules. "The user" is the person whose machines these are.

Shell, file, GPU or GUI access to another machine, or letting a remote agent use one local service through a Cloudflare tunnel. Three layers each have to work: the network reaches the machine, the OS lets you log in, and the app lets you control it. A mesh VPN only gives the first.

## Needs

- `ssh`; for shell on Windows, Linux or macOS the `tether` client ([soffits/agent-tether](https://github.com/soffits/agent-tether)), which talks to a boot-time tailcat SSH service on the target: no inbound ports, no VPN account. Install per its README; its own guide covers setting up a machine (the user pastes one bootstrap line), status, uninstall and troubleshooting. A vendored copy (named in `local.md`) is never edited: fix bugs upstream, with tests there.
- Per route: Tailscale, EasyTier or cloudflared. Python 3.11+ for the host-bridge templates.

## How

1. Work out which machine the user means; ask only if two readings would hit different machines. Check what exists before building: `tether list`, the references below, and whether the client in use already has a released bridge for the need.
2. Prove where commands run before changing anything: `tether ssh <m> hostname` (on Windows also `whoami; [System.Environment]::OSVersion.VersionString`). Test shell and desktop control separately.
3. Pick the route, preferring a userspace client on the agent's machine started on demand; a sidecar only when the daemon must be always on or shared; an authenticated HTTPS tunnel when the target cannot join a mesh; public SSH or wide firewall openings last.

   | Need | Route |
   |---|---|
   | Shell, files, builds, GPU jobs | `tether` over Tailcat; EasyTier (no-account mesh) or Tailscale (devices already enrolled) as alternatives |
   | GUI apps | A computer-use driver or authenticated MCP bridge on the target, once a network path exists |
   | GUI dev work on the user's own screen (Godot, game frontends) | The agent builds and tests on its side and pushes; the user opens the editor. Rendering checks: `game-development` |
   | A coding agent with its own remote mode | Its built-in pairing (`opencode pair --remote` for OpenCode) |
   | One service | Expose just that service with auth, no shell |
   | Always-on service on the user's machine (an API or media server) | LAN bind with an API key and a subnet-scoped firewall rule; from outside, `127.0.0.1` behind Tailscale `serve` |

4. Report each capability as tested, documented but untested, or needing setup. To confirm something appeared on the user's screen, look through the same client or ask them.
5. It works when `tether check <machine>` passes and a read-only command works as the intended user (GPU or GUI separately, if needed). Afterwards remove temporary forwards and stop on-demand daemons, unless lasting access was asked for.

## Watch out

- The desktop client, the agent's machine, the automated browser and the remote machine are different places, and a screen shown inside an app may be the server's desktop. A window-metadata reply proves only that metadata arrived.
- Never load a shared machine's CPU on purpose (busy loops, stress tools, load tests), and give runs over an hour a resume point.
- Tailcat and Tailscale are separate tools despite the names. Tailcat's public relays have no uptime promise, so it is wrong for an always-on service. Putting a service on the user's tailnet joins their account: get their yes first.
- A Quick Tunnel has no auth of its own: short sessions behind Basic Auth only; anything reused or with host control goes through a named tunnel behind Cloudflare Access. EasyTier can print its network secret and its listeners have no auth.
- A bad change on home network gear (an OpenWrt router) cuts the agent off: keep the rescue plan in the install's notes before touching it.
- Don't add a new public service (relay, tunnel endpoint) to a server whose address already carries something the user depends on: if the new service gets that address blocked or flagged, the old one goes down with it.
- Anything that takes more than a few seconds runs detached on the target: `tether spawn <target> [--log FILE] -- <command>` starts it in its own session and returns, and its log is read in later calls. A call that waits holds a channel of the target's shared `tether` connection, and a dropped link ends it. Never rely on `nohup` on a macOS target: its service has no console and `nohup` exits 127 without starting the command (`references/tailcat.md`, "Gotchas").

## Flaky dials

A `tether` call that ends with exit 255, `Connection timed out during banner exchange`, `Connection closed by UNKNOWN port 65535` or `Dial: context deadline exceeded` got no connection: the command never ran or lost its link, and the error says nothing about the command. The usual victim is the first call after a pause, when the target was idle and asleep or only awake in short windows. Rerun it a few seconds apart, up to three times, and run `tether ping <target>` before telling the user anything about the machine. `tether stop <target>` clears a stuck shared connection. Calls to one target share one connection, each call a channel on it, so a failed open hits only the call that tried it and a command that waits for minutes does not block the others. Causes and fixes on the target: the agent-tether guide's "Flaky dials" and `references/tailcat.md`, "Connection failures".

## When

- Before setting up tailcat by hand, or when a connection fails (timeouts, zombie relay, forward mode for a shared service), read `references/tailcat.md`.
- Before using EasyTier, read `references/easytier.md`; before running Tailscale from a container with its own tag, `references/tailscale.md`.
- Before exposing one endpoint on someone's machine through a Cloudflare tunnel (MCP bridges), read `references/cloudflared-mcp-bridges.md`; its launcher is `templates/host_bridge.py`, with the Docker variant `templates/docker-compose.quick-tunnel.yml`.
- Before setting up a machine's login, sudo without a typed password, or choosing which credential to ask for, read `references/logins.md`.
- Before the user travels, or when installing on a host in a country that blocks common download sites, read `references/travel.md`.
- When an IoT device will not answer across network segments, read `references/device-network-diagnosis.md`.
