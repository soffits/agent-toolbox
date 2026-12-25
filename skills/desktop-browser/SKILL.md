---
name: desktop-browser
description: "Use when driving the desktop or the browser an agent shares with a person: opening pages, clicking, typing, screenshots, tabs and profiles, signing in to sites, reading Reddit, or handing control to the person."
license: AGPL-3.0-or-later
compatibility: "Python 3.11+, Node.js 22+ and agent-browser (npm) on a machine with Chromium started with a DevTools port; the shared-desktop parts need a desktop session."
---

# Desktop and its browser

Read `local.md` next to this file first when it exists: this install's desktop and launchers, which browser profile is whose, the user's live view and handoff link, the secret store, and its own site notes.

## Needs

- `scripts/browser.py`, which wraps [agent-browser](https://github.com/vercel-labs/agent-browser) (npm, Apache-2.0) attached to the browser's DevTools (CDP) port. Below, `browser` means running that script (an install usually links it onto `PATH`). `browser help` lists its commands and settings (the `[browser]` table of the toolbox config file).
- On a desktop machine, a CLI for the whole screen (screenshot, click, type, keys, windows, clipboard, accessibility tree); `local.md` names it.

## How

1. `browser` finds the live DevTools port (it changes on every start) and starts the browser through the configured launcher when it is down. Tab ownership follows the session id (`--session <id>` or the `session_env` setting).
2. `browser tabs` lists profile, title and origin, never full URLs (they can hold tokens); profiles come from `scripts/chromium_profiles.mjs` (cache: `scripts/chromium_profile_cache.mjs`).
3. Open a tab with `browser new [<profile>] <url>` (never agent-browser's `tab new`: it opens in CDP's default context, usually the user's own profile), then the agent-browser loop: `snapshot`, `click @e3`, `fill`, `read`, `eval --stdin`, `screenshot <file>` (guide matched to the installed version: `browser skills get core`).
4. Passwords and codes go in with `browser fill-secret`: the value stays off argv and output, and it reaches cross-origin iframes.
5. Before the reply, `browser done` closes the tabs this session opened.
6. For what agent-browser lacks (`Storage.getCookies`, virtual authenticators) use CDP directly: `browser get cdp-url` prints the endpoint.
7. Reddit blocks plain HTTP from a server: `scripts/reddit-read --help` reads search results, a sub, a thread or a sub's rules through the shared browser. A thread comes from Reddit's own comment tree with every reply at any depth; when the post counts more than that, the last line says so (Reddit serves the rest to nobody), and a read that can't finish fails. Read a sub's rules (`reddit-read rules <sub>`) before posting or joining. Reddit's terms allow automated collection only through its API, so read only the few pages a task needs, never in bulk. Reading through a real browser is low-volume and started by the user; Reddit's API with OAuth is the compliant route for anything larger.

## Watch out

- After any desktop or browser action that matters, take a screenshot (whole screen, or `browser screenshot <file>`) and look at it before saying it worked.
- When the user can watch the desktop and take control (a live view), their control wins: `[browser] control_check` and the desktop CLI refuse input while they hold it; screenshots and reads still work. Wait for control to come back. Raw input or CDP scripts skip the check, so use the launchers. Leave windows you didn't open alone.
- For a handoff (a password, a passkey prompt, a CAPTCHA that won't pass) send the user the live view's link. What needs their own device (a local passkey, a fingerprint reader, a USB key) happens there, and they hand back a cookie, HAR or file.
- The active tab is shared by every session using the browser: pin yours in the same shell command as each snapshot or click (`browser tab <id> && agent-browser ...`). `@eN` refs belong to the tab active at snapshot time and can be gone by the next command ("Unknown ref"), so take the snapshot and the click in one command.
- Run agent-browser only through the `browser` wrapper. A bare `agent-browser` does not know the DevTools port and launches its own separate Chromium (not the shared one, so its tabs and logins differ from what `browser tabs` shows), where a bot check that passes in the shared browser can loop.
- A click refused as "covered by <div>" (an ad overlay or sticky layer): click through the DOM (`eval --stdin` with `el.click()`) or send CDP `Input.dispatchMouseEvent` (move, press, release) at the element's centre, and close any tab the page opens (`browser tab close <targetId>`).
- A card number, CVV or password filled with `fill-secret` must never show in a screenshot or page text you read back: confirm by field length or the site's masked last four. Tell helpers doing payment or login forms the same, since their transcripts are kept like any other session.
- `browser done` closes only what this session opened with `new`. Anything opened another way (the desktop CLI, the launcher, a throwaway browser) is yours to close: `browser tab close <targetId>`, the desktop CLI's window close, kill by PID.
- `browser` refuses `cookies clear`: it logs the profile out of every site, the agent's own accounts included, and profiles are usually left out of backups. The same goes for any profile-wide reset (agent-browser's own `cookies clear`, `Network.clearBrowserCookies`, `Storage.clearDataForOrigin` on a whole profile, deleting `Cookies`). A cookie for one task goes into a throwaway browser with its own `--user-data-dir`; one put into the real profile comes out again by name with `Network.deleteCookies`.
- A stderr notice like `⚠ Chrome ... is behind` is agent-browser's own nag. The shared browser updates however this install keeps it (`local.md`), so don't update it yourself.
- When the user's profile and the agent's share one data directory, they share one CDP endpoint: check which profile a tab belongs to before acting, and use the user's profile only for the task they asked for.

## When

- Before opening pages for a sign-in, invitation or sign-up, or when a site rejects a login (Google's "may not be secure"), and for recording a login as a HAR, handing a signed-in session to a CLI, password managers, passkeys and one-time codes, read `references/sign-ins.md`. It uses `scripts/chromium_cookie_copy.mjs` (default domain filter in `scripts/chromium_cookie_domains.mjs`) and the passkey scripts `scripts/passkey_vault.py` and `scripts/passkey_click.py` (`scripts/cdp_page.py` over `scripts/json_socket.py` is their DevTools client).
- Before naming a browser or profile, confirming which profile a tab belongs to, or downloading a file through a tab, read `references/profiles.md`.
- When the browser won't start after a rebuild, before switching or removing a browser, for persistent installs or desktop appearance, read `references/browser-upkeep.md` (it uses `scripts/chrome_for_testing_install.sh`).
- Before running an outside desktop app you can't trust with this machine's files or logins, read `references/outside-apps.md` (throwaway user, nested display, cleanup, and what that wall leaves open).
