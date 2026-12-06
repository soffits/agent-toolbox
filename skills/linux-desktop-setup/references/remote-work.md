# Working on someone's Linux machines over SSH

Connecting (the tether client over Tailcat, keys, temporary sudo): `remote-machine-access`.

## Setup work

Work the setup from a progress file (`<scratch>/<machine>-setup/PROGRESS.md`) listing each step, and remove any temporary sudo file at the end.

Everything of the agent's (keys, helper scripts, address files) goes in `~/.config/<agent name>/`, apps under `~/.local/share/<app>/`; nothing loose in `~`. To get a long string (public key, token) onto the user's machine, they run `tailcat > ~/.config/<agent name>/<file>` and the agent pipes the content into that address.

## Shell and long jobs

Check the remote login shell before sending command chains: CachyOS defaults to fish (some Arch-based installs do), which rejects bash syntax (`for ...; do`, `a=$(...)`). Write the steps to a local script and run it with `tether run <machine> script.sh`.

Before any long remote job, make sure the machine stays awake: check it is on AC (`cat /sys/class/power_supply/AC*/online`) and that sleep on AC is off (`odm-laptops.md`, "Keeping it awake"). A laptop on battery suspends by the battery profile mid-job, and an SSH timeout then looks like a crash. Suspend only pauses the job; after wake, check it resumed before rerunning anything.

Long remote jobs (builds, large downloads): start them detached on the target (`setsid nohup <cmd> > <log> 2>&1 < /dev/null &`), never inside the SSH call, then run a small local poll script as a background process with notify-on-complete that checks `pgrep` every couple of minutes and prints the log tail when the job exits. SSH calls time out long before such jobs finish.

A locked screen doesn't affect SSH work or background services; only suspend does. To lock the user's session remotely: `loginctl lock-session <id>` (seat0 session from `loginctl list-sessions`), verify with `loginctl show-session <id> -p LockedHint`.

## Firewall on CachyOS and similar

CachyOS enables `ufw` with incoming denied by default, so any LAN service (a file-sharing app, a web or API server) is silently unreachable until a rule exists. Check `sudo ufw status verbose` first. Remove a rule when its need ends. For LAN-only services scope it to the subnet: `sudo ufw allow from 192.168.1.0/24 to any port <port> proto tcp comment '<why>'` (read the real subnet from `ip -4 -br addr`). Outbound-only tools (Tailcat, Tailscale) need no rule.

## GUI control of a remote KDE Wayland machine

Most setup work needs only SSH; say so when the user offers to install a GUI driver, and offer screenshots or asking them to click as the fallback. Before installing a desktop-control driver such as cua-driver (trycua) on KDE Plasma Wayland, check whether its published Linux binary now includes the `portal-libei` input backend (tracked in trycua/cua issues 1982 and 2004): without it, KWin captures work but clicks and typing silently do nothing, because KWin offers no wlroots virtual-pointer protocol. Workable without it: XWayland-only apps, an X11 session, or a Nix build with `--features portal-libei`. An agent reaches cua-driver over local stdio, so a remote machine also needs an authenticated MCP bridge.
