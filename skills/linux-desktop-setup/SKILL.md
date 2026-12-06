---
name: linux-desktop-setup
description: "Use when choosing, installing, fixing, or restyling Linux on a user's machines: distros, hardware support, drivers, installers."
license: AGPL-3.0-or-later
compatibility: "A Linux machine to change; root or sudo for installs."
---

# Desktop Linux on a user's machines

Read `local.md` next to this file first when it exists: where the user's machines and their recorded hardware are kept (device notes), their habits and house rules. Read the device note before touching a machine, and write new hardware facts and plans back to it.

## Needs

- The machine itself (root or sudo) or the user at a live USB. Over SSH, the route from `remote-machine-access`.
- The exact model: `references/distro-choice.md` says how to read it when unknown.

## How

1. Choosing a distro: ask what the machine is for (gaming, dev, daily use, always-on server) and how much upkeep the user accepts. Judge popularity by real data, and use "best distro" articles only for trade-offs (immutable, rolling, fixed release). Give one pick, the alternative, and the reason.
2. Checking hardware support: look up the exact board or SoC, and run the live-USB checks on the real machine before installing, since only it shows which driver binds. Have the user update the BIOS from Windows before wiping it: vendor updaters are usually Windows-only.
3. Guiding an install or fix: a short copy-paste command and the one output line that shows it worked; also a GUI route when a command looks complicated (Dolphin: Ctrl+L opens a folder, Kate: Ctrl+G jumps to a line). A command or app name from memory is marked as such, with the menu path as fallback. A package group or meta-package (`fcitx5-im`, `cachyos-gaming-meta`) gets one line on what it pulls in and why.

## Watch out

- Read the current docs (ArchWiki, the project's install page, `pacman -Si`) before the first install command and name them in the report: memory gets details wrong.
- Apple Silicon: Asahi Linux's per-generation feature page (`asahilinux.org/docs/platform/feature-support/<gen>/`) decides; "Installer: no" means not installable, whatever blogs say.
- Laptop extras (fan, performance mode, keyboard light, charge limit): read the kernel.org doc page and the `drivers/platform/x86/<name>.c` source for the exact feature. News summaries list headline features and omit the one you need.
- NVIDIA RTX 50 (Blackwell) needs the open kernel modules (`nvidia-open`). Hardware that needs out-of-tree DKMS modules favours a mutable distro; immutable ones make them awkward.
- Live-USB edits vanish on reboot: rerun the installer without restarting.
- Don't make the user type or paste long strings; push them over the existing channel.
- A service that needs an inbound port gets a rule scoped to its users, and the report says what was opened. A restyle ("make it nicer") changes looks only: list every panel item, launcher, workspace and window button first, and check each is still there in the after-screenshot, because a missing button reads as breakage.
- Prove automation that reboots or changes packages by running the real cycle once (force the trigger, reboot, check services returned), not by reading the timer list; check `loginctl list-sessions` first so the test reboot kills nobody's session.

## When

- Before identifying an unknown model or weighing distro popularity, read `references/distro-choice.md`.
- Before installing packages or picking `foo`, `foo-bin` or `foo-git` from the AUR, read `references/packages.md`.
- When an installer fails (Calamares log triage, a known SIGPIPE case), read `references/installer-failures.md`.
- Before setup over SSH (progress file, where the agent's files go, fish shell, keeping the machine awake, long detached jobs, locking the screen, firewall, GUI control on KDE Wayland), read `references/remote-work.md`.
- Before touching a rebadged ODM laptop (drivers, charge limit, live-USB checks, always-on use, keeping it awake), read `references/odm-laptops.md`.
- Before setting up an input method (fcitx5) on Plasma Wayland, read `references/input-method.md`.
- Before setting up daily unattended updates with a reboot only when needed (pacman-offline), or testing them end to end, read `references/unattended-updates.md`.
