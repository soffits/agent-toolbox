# Browser and desktop upkeep

Part of `desktop-browser`; read its SKILL.md first. This install's launcher, browser install and desktop: `local.md`.

## Browser won't start after a container rebuild

A new container gets a new hostname, and Chromium then hangs on "profile is in use by another Chromium process ... on another computer" because `SingletonLock` still points at the old host. A good launcher removes the stale lock itself when its owner is gone. If Chromium was started some other way, confirm the lock's hostname (`readlink <data dir>/SingletonLock`) differs from `hostname` and no live Chromium uses that `--user-data-dir`, then remove `SingletonLock`, `SingletonCookie` and `SingletonSocket` and close any `xmessage` dialogs. Kill them by PID (`pgrep -x xmessage`), never `pkill -f` with a pattern that also matches the running shell command.

## Switching or removing a browser

1. Read the current launcher and profile; check candidates with `command -v` and `--version`. To go back to a previous browser, reconnect its original data directory. A different brand needs fresh profiles or its import flow, since cookies, passwords and extensions stay behind.
2. For a same-product migration copy, fully close both browsers first (Chromium may flatten its args into one string in `/proc/<pid>/cmdline`, so match loosely), keep rollback copies, skip singleton files and `DevToolsActivePort`, and hash-check the copy.
3. Update the launcher, `[browser]` in the toolbox config file and every script that reads the profile path (grep your scripts, skills and tool folder for the old path).
4. Set the default browser with `xdg-settings` and `xdg-mime` (`http`, `https`, `text/html`) and read each back.
5. Check the running executable, profile names and a real page load separately.
6. Remove only the old program files, links, installer and menu entries. Keep its personal data unless the user asks to delete it, and leave wallpaper, fonts and panels alone.

## Persistent installs and desktop appearance

- In a container, often only the home directory survives an image update; anything installed elsewhere comes back as the image ships it. A browser ZIP can live under the home without apt or root: check the download against the publisher's digest, keep executable modes, check shared libraries, and do a real headed page load. Use versioned directories with a `current` link. ZIP installs need manual security updates. For Chrome for Testing, `scripts/chrome_for_testing_install.sh [VERSION|stable]` (installs under `$CFT_BASE`, default `~/.local/opt/chrome-for-testing`; unpacks under `$TMPDIR`, default `/tmp`, which must allow execution) does the digest, zip and shared-library checks before the `current` link moves; the headed page load is still yours.
- Minimal images may lack an SVG loader (librsvg/GdkPixbuf), so SVG-only icon themes show blank launchers; use raster icons.
- Save Xfce settings with `xfconf-query` (xfconfd caches the XML files).
- Don't run `xfce4-panel --restart`: on a container desktop the panel can hold the session's D-Bus, and its exit can take the session down.
