# Tailcat

Tailcat links two machines through an encrypted tunnel with no Tailscale account and no OS routing changes. It tries direct UDP and falls back to a DERP relay. It's experimental, and shared relays have no uptime promise. Docs: https://github.com/tailscale/tailcat (README, INSTALL, SECURITY). Flags may change between versions; check `tailcat --help` and `tailcat serve --help` on the installed build.

Setting up and using a machine is the agent-tether flow (its own guide, linked from `SKILL.md`, has the per-OS install details and troubleshooting). The user's machines and their rules: `local.md`. This page explains how it works and what goes wrong.

## How it fits together

- The **target** runs `tailcat serve --key=<saved key> --allow=nodekey:<client keys> --ssh-authorized-keys=<file> ssh` as a boot-time service: a systemd user unit with lingering on Linux, a LaunchDaemon with `UserName` on macOS (tailcat is in Homebrew core, not on GitHub releases for Mac), a Scheduled Task on Windows. The saved key plus `--fixed-region` (baked into the address) keeps the address stable across restarts.
- The **client** (`tether`) has its own tailcat client key (`tailcat genkey --client`) and its own SSH key. `--allow` makes the server ignore every other client; a fresh `--key=new` client simply times out. `tether check` tests both ways.
- System ssh runs with tailcat as the ProxyCommand (`tether proxy`). `tailcat ssh ADDR -i KEY ...` ignores `-i`: everything after the address goes to the remote as a command. tailcat's SSH server has no SFTP, so scp needs `-O`, and no port forwarding (`-L` gives `unsupported channel type`). `tether` handles all of that.
- `tether ssh`, `run`, `push` and `scp` calls to one target are channels on one SSH connection (OpenSSH `ControlMaster`) carried by one tailcat client: the first call opens it, it closes after 300 seconds without a running command (`TETHER_MUX_IDLE`), and `tether stop <target>` closes it now. Parallel callers never compete for the client key, and a long command does not block short ones.
- The address contains the tunnel's pre-shared key: keep it out of notes and skills. With `--ssh-authorized-keys` it grants no shell by itself, so receiving it in a private DM is fine. Always use the `ssh` service (`no-auth-ssh` gives a shell to anyone with the address) and serve only what is needed (no `serve all`, no exit nodes).

### Windows target

The agent-tether installer registers the Scheduled Task. By hand: the action is the `tailcat.exe` path from `(Get-Command tailcat).Source` (winget puts it under `AppData\Local\Microsoft\WinGet\Packages\...`), and `-ExecutionTimeLimit ([TimeSpan]::Zero)` is required, since the default 3-day limit kills it. A desktop that sleeps on AC drops the connection (`powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE`); the installer's `-NoSleepOnAC` fixes that, and the user should hear that an always-awake desktop costs power.

## Connection failures

- **`Dial: context deadline exceeded` on the first connection after a pause, rerun works**: the target was asleep (agent-tether's troubleshooting; install with `--stay-awake`). Typical on a Mac with idle sleep and short Power Nap dark wakes; on a laptop, closing the lid still sleeps it. One or two failed dials prove neither that the machine sleeps nor that its user is away: run `tether ping <target>`, then retry the command up to three times a few seconds apart before telling the user anything about the machine's state.
- **New dials time out while the target is healthy**: two live tailcat clients share a client key (server log: `derp-<n> does not know about peer [...], removing route`). `tether ssh` calls share one client, so look for a `tether ping`, a forward, another tool using the same key folder, or a leftover process; agent-tether's key pool is the fix, and a `tailcat forward` goes through `tether forward` for the same reason. Check this side first with `pgrep -af bin/tailcat` and `ps -o pid,etime,cmd -C ssh,scp`: killing a job's wrapper script does not kill its `ssh` and `tailcat` children.
- **Zombie relay session.** `tailcat serve` holds one long TCP 443 session to its DERP relay plus a control-plane one, with no liveness check. If they are silently dropped (NAT ageing, relay reaping), the process stays alive with dead sockets, the supervisor sees it running, and every dial times out until it is restarted. This one is in the relay link, outside the agent's control; the mitigation is a watchdog on the target that restarts the service when a hairpin self-ping fails (an install that has one describes it in `local.md`).
- **Target off, offline or the service stopped**: `tether ping` times out. Check the supervisor on the target (`systemctl --user status agent-tether`, `sudo launchctl print system/agent-tether`, `Get-ScheduledTask`).
- **After a restart of the target**, the first dials can time out while the relay re-registers; try a few `hostname` calls a few seconds apart. `echo ok` doesn't prove file copies work: test a real `scp` of a few MB.

## Gotchas

- Each machine gets its own SSH key and client key(s). Never ask a user to hand-type a key: deliver it through the bootstrap line, or a bare `tailcat` pipe (next item).
- Bare `tailcat` (no arguments) accepts one connection and writes it to stdout: no shell. If a user pastes an address from a bare run, don't try to log in; use it to deliver a file (`tailcat > <path>` on their side, pipe the content in from here) or ask them to restart it as `tailcat serve --ssh-authorized-keys=<pub> ssh`.
- The public relays carry no uptime promise and the CLI and wire format may change. Fine for remote control; for a service called constantly (a model API) recommend a managed network, and state the trade-off if the user declines.
- tailcat ignores the SSH login user (it uses its own account for the service's user); the user name in `user@host` only labels.
- Use the absolute tailcat path in scripts: background shells may not have `~/.local/bin` on PATH (`tether` looks in the usual places).
- macOS: launchd holds a job without `ProcessType` under resource limits, and everything started under it inherits them, so builds over the tether run at background priority on a few cores. `install-macos.sh` sets `ProcessType` to `Interactive`; an older install needs the key added to its plist and the service booted out and back in (needs the owner's sudo, and cuts whatever runs over it). The same holds for any launch agent that compiles; `ps -o pri` on its children shows it (about 20 throttled, 31 normal).
- A command run over the tether on macOS gets a short PATH without `/usr/sbin` and `/sbin` (no `sysctl`, `scutil`, `pmset`) or Homebrew: set `PATH=/opt/homebrew/bin:/usr/sbin:/sbin:/usr/bin:/bin` at the start of the remote command, or use full paths.
- Anything longer than a few seconds runs detached on the target: `tether spawn <target> [--log FILE] -- <command> [args...]` starts it in a new session (`setsid`, else perl or python3; `Start-Process` on Windows) with stdin from `/dev/null` and its output appended to the log, prints the pid and fails if the job is gone after a second; read the log in later calls. The command gets the session's short PATH and the home folder as its directory: use full paths or `-- bash -lc '<shell line>'`. On a macOS target `nohup` does not work, whatever the redirections: the service has no console, so it stops with `nohup: can't detach from console: No such process` (exit 127) and the command never starts, silently when its output goes to a file. A job that keeps one of the session's streams open holds the session, and `screen -dm` started inside a session that stays open may never run.

## Using a service someone shares (forward mode)

Someone may send a zip for a Windows machine (`tailcat.exe`, `address.txt`, `access-key.txt`, `CONNECT.bat`, README) that serves one port, for example an OpenAI-compatible model server. Don't run the `.exe`: read the README and `CONNECT.bat` for the address and port mapping, download the checksum-checked Linux release (`gh release download v<ver> -R tailscale/tailcat -p 'tailcat_<ver>_linux_amd64.tar.gz' -p checksums.txt`, then `sha256sum -c`), and copy the address and key files to the secrets folder for that service (mode 600). Start the forward as a background job with its own state folder so it doesn't touch a saved default key:

```bash
HOME=<scratch>/tcstate ./tailcat --key=new forward "$(tr -d '\r\n' < address.txt)" 18080:8080 > tailcat.log 2>&1
```

Then check it with `curl -s http://127.0.0.1:18080/v1/models`. Such servers can go away at any time, so run the measurements that were asked for first, before other work.

When the work is done, whoever runs the listener closes its window. Keep it a manual session unless lasting access is asked for; then use the fixed-address recipe above (saved key + `--allow` + both auth layers), or a managed private network plus normal OpenSSH when the machine is already on one.
