# Unattended updates on Arch/CachyOS

For an always-on Arch-based machine that should update itself daily and reboot only when there is something to install.

## Pick: pacman-offline (CachyOS repo, on the CachyOS wiki "Post Install > Offline System Update")

Why: it is the distro-documented way, only systemd units plus two small scripts, and it installs during a reboot before services start (no half-updated running system, no live kernel-module mismatch). Unattended `pacman -Syu --noconfirm` from a timer is the dirty option: it updates under running services and leaves the old kernel's modules missing until reboot.

Read the installed files before configuring (`pacman -Ql pacman-offline`, then `cat` the units and `/usr/bin/pacman-offline`); behaviour is small and readable, and flags may change.

## How it works (0.3.x)

- `pacman-offline-prepare.timer` downloads updates daily and arms `/system-update` only when there are any; the next reboot installs them and reboots again (a soft reboot unless the kernel changed).
- `pacman-offline-reboot.timer` (03:00 + 2h random) reboots into the update. Enabled directly, it triggers `systemd-reboot.service` every night, so instead make prepare arm it only when updates were downloaded, with a drop-in:
  ```ini
  # /etc/systemd/system/pacman-offline-prepare.service.d/nightly-reboot.conf
  [Service]
  ExecStart=
  ExecStart=/usr/bin/pacman-offline -y -t
  ```
  `-t` runs `systemctl start pacman-offline-reboot.timer` only after a successful download (the no-updates path exits before it). Started (not enabled) timers vanish after the reboot, so it re-arms only on the next real update.
- A pacman PreTransaction hook runs `pacman-offline -a`, so a manual update (cachy-update, pacman, paru) cancels a pending offline update; leaving cachy-update's tray/`arch-update.timer` alone is fine.
- The wiki's optional `Include = /etc/pacman.d/offline.conf` (ignore kernels during normal `-Syu`) is not needed for this; skip it unless kernels should be updated only offline.
- Also enable `paccache.timer` (pacman-contrib, weekly, keeps 3 versions); the cache grows to many GB on CachyOS.
- AUR packages are not updated by this; that stays manual (paru).

## Setup steps

1. Needs root: over SSH, use the temporary sudoers route from `remote-machine-access` and remove it after.
2. `sudo pacman -S --needed pacman-offline`, write the drop-in, `daemon-reload`, `sudo systemctl enable --now pacman-offline-prepare.timer paccache.timer`.
3. Run `sudo systemctl start pacman-offline-prepare.service` once and read its journal.

## Test the whole cycle for real

Right after a manual update there is nothing to install, so manufacture one pending update:

1. Check nobody is using the desktop: `loginctl list-sessions` (only greeter/manager sessions = safe to reboot).
2. Downgrade one tiny, harmless package from the Arch Archive (`archive.archlinux.org/packages/w/which/...pkg.tar.zst`), `sudo pacman -U --noconfirm` it.
3. Start prepare; confirm `/system-update` exists and `systemctl list-timers pacman-offline-reboot.timer` shows a night slot.
4. `sudo systemctl reboot`, reconnect after ~1-2 min (a boot-time remote-access service comes back on its own), then check: package version back to current, `/system-update` gone, `journalctl -b 0 -u pacman-offline.service` shows Finished, the user services that should run at boot active.

Off switch: `sudo systemctl disable --now pacman-offline-prepare.timer`; cancel one pending: `sudo pacman-offline -a`. Record the setup in the device note.
