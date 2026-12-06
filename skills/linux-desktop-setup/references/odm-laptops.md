# Rebadged ODM gaming laptops on Linux

Many gaming laptops are Tongfang, Clevo or Uniwill boards sold under brand names that hide the maker (TUXEDO, XMG, Schenker, Eluktronics and many regional brands). Search Linux support by ODM and board code, beyond the brand. To identify a model whose DMI shows only a short code, match CPU + GPU against store listings. The vendor's Windows "control center" does not run on Linux, so fan, performance-mode, keyboard-light and battery features depend on a kernel driver.

## Drivers and what they actually do

- `bitland-mifs-wmi` (in-kernel from 7.1, checked 2026-12-06; the patch was first posted as `tongfang-mifs-wmi`; WMI GUID `B60BFB48-3E5B-49E4-A0E9-8CFFE1B3434B`): platform profiles, CPU/GPU/SYS fan RPM, CPU temperature, keyboard light, GPU mode (hybrid/discrete/uma) and fan boost. It has no battery charge limit. Performance and full-speed modes need the barrel (DC) charger, not USB-C.
- `uniwill-laptop` (in-kernel): battery charge limit through `charge_control_end_threshold` (1-100%) or `charge_types` (Standard/Trickle/Long Life), plus sensors. It only binds to devices it recognizes. Newer kernels refuse thresholds on boards that implement them badly, because forcing them can damage the battery.
- `tuxedo-drivers` (out of tree, AUR) + TUXEDO Control Center: often works on rebadged boards, sometimes after a small vendor-ID patch from the community.

Don't promise any of these features from driver docs alone: a rebadged Tongfang board can bind none of them (some load only `asus_wmi`, with no platform profile or charge-limit files). Report features as confirmed only after the checks below run on the real machine.

## Live-USB checks to hand over

```
cat /sys/class/dmi/id/board_name
lsmod | grep -iE 'uniwill|bitland|mifs|tuxedo'
ls /sys/class/power_supply/BAT*/ | grep -i charge
```

## Keeping a laptop plugged in around the clock

- The main hardware risk is the battery swelling from sitting at 100% while warm. The charge limit is the prerequisite.
- If Linux exposes no charge limit, try in this order: a BIOS battery-care option, the Windows control center setting before wiping (some ECs keep it), tuxedo-drivers. If none of them works, don't keep it plugged in 24/7.
- Never force-load `uniwill-laptop` (or set a threshold) on a board it doesn't list: its kernel doc warns unvetted thresholds can damage the battery. Check `modinfo uniwill_laptop | grep alias` against `/sys/class/dmi/id/sys_vendor` and `board_name` to see whether the board is listed.
- Intel's Vmin-shift degradation affects socketed 13th/14th-gen desktop CPUs; Intel states the mobile HX/H parts are unaffected.

## Keeping it awake (Plasma)

1. Read the user's own settings first and keep them: `~/.config/powerdevilrc`, `[AC][SuspendAndShutdown]` with `AutoSuspendAction=0` and `LidAction=0` means no sleep and lid ignored on AC.
2. PowerDevil inhibits logind only while a Plasma session runs (ArchWiki "Power management"). For the time after a reboot before login, add `/etc/systemd/logind.conf.d/10-lid-on-ac.conf` with `[Login]` + `HandleLidSwitchExternalPower=ignore`, then `sudo systemctl kill -s HUP systemd-logind`.
3. Verify: `busctl get-property org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager HandleLidSwitchExternalPower` returns `"ignore"`, and `systemd-inhibit --list` shows PowerDevil blocking `handle-lid-switch`.
4. Leave the battery profile alone, so an unplugged laptop still sleeps instead of draining flat.
5. Recommend running with the lid OPEN and the screen blanked: closed, the hot keyboard deck heats the panel and the heat stays trapped. The lid-ignore setting is only a safety net for an accidental close. Suggest raising the base for airflow, and measure temperatures under a long full load.
