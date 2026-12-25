# Running an outside desktop app walled off

For an app whose code you have no reason to trust with this machine (a vendor's desktop client, a test build): it must not read the notes, secrets, sessions or shared desktop. A virtual machine or container is the stronger wall; use one where the machine allows it. What follows is for a Linux X11 desktop with sudo and neither, or no user and mount namespaces to sandbox with.

## Set up

1. Get the package from the vendor and check its signature or checksum. Note which system packages you install for it, so exactly those come out again.
2. A throwaway user with no extra groups and an empty home of mode 700. Then check, as that user, that the real homes, secrets and runtime directories can't be read: a home that is readable by "others" is open to it.
3. A nested X server (`Xephyr :2 -auth <cookie file>`) with its own cookie, a copy of which goes to the new user. Programs on one X display can read each other's windows, keys and clipboard, so the app never gets the main display; that display keeps access control on (`xhost`), with no entry that lets every local user in.
4. Start it with `env -i` and only HOME, USER, PATH, DISPLAY, XAUTHORITY and LANG: inherited variables carry tokens, proxies and session sockets.
5. A Chromium-based app needs `--no-sandbox` where user namespaces are missing. The separate user is then the only wall.

## What the wall does not cover

Without a network namespace the app shares the network and every localhost port. List what listens there: a browser's DevTools port has no password and hands over every login in that browser, and other local services may be as open. Stop them for the run, block the new user from them with the firewall, or use a stronger wall.

Give the app no credentials. When it has to sign in, do the sign-in outside (the person's or your own browser) so that only the callback code reaches it, and know that it then holds a session.

## Clean up

Sign out in the app, end all of the user's processes and the nested server, delete the user with its home (`userdel -r`), remove the installed app and the packages noted above, and the cookie and temp files.
