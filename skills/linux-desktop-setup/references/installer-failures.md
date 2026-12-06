# Installer failures (Calamares: CachyOS, Manjaro, EndeavourOS)

1. The error dialog uploads the log to a paste URL. Fetch it with a desktop User-Agent, strip the HTML tags, and unescape entities.
2. Search for `Installation failed`, then read the traceback and the job just before it. Ignore the noise: Qt `WARNING`s, portal errors, `Could not inhibit sleep`, smartctl failures on zram.
3. Check the earlier jobs to see how far it got (partition table, filesystem created, mount), so the user knows whether the disk is already wiped.
4. Search the distro forum for the exact failing command. Present a forum workaround as a forum workaround, not as a tested fix.

Known case: the `mount` job fails with `umount -v ... died with SIGPIPE`. The workaround reported on the forum is to remove `"-v", ` from the `umount` call in `/usr/lib/calamares/modules/mount/main.py`, then rerun the installer in the same live session.
