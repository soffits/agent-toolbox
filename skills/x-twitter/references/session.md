# Getting a session and editing the profile

`twr login --guide` lists the ways in: env `TWITTER_AUTH_TOKEN` + `TWITTER_CT0`, browser extraction (`twr login`), or `twr login --cookie '<full Cookie header>'`. `twr doctor --json` diagnoses query-ID and transaction-id drift.

## From the account holder (first choice)

X flags a sign-in from a server's automated browser or an unfamiliar device ("We've temporarily limited your login" at the username step), and retrying only extends the limit.

1. The holder logs in from their own normal browser (private window) and hands over a HAR or the `Cookie` request header through a private file route or the password manager, never in chat. They close the window rather than log out: logging out invalidates `auth_token`.
2. When they say it is there, look in every handoff place (`local.md`).
3. Download into a `chmod 700` scratch folder, then `python3 scripts/har_cookies.py <file.har> <output folder>` (`--help`). It writes `cookie-header`, `auth_token` and `ct0` (mode 600), prints only cookie names, and warns on a real logout request (the `bundle.Logout.*.js` chunk loading is harmless).
4. `twr login --cookie "$(cat <output folder>/cookie-header)"`, then `twr status --json` and a few `--policy read_only` reads.
5. Save the cookies as hidden fields on a password-manager secure note (the master copy); read it back and compare with the working copies.
6. Delete the HAR from the handoff place and locally at once: it holds the account password from the login form.

## Fallback: signing in yourself

Only when the holder cannot do the above. In the shared browser's agent profile (skill `desktop-browser`): username and password are on one page; focus each field and set it with CDP `Input.insertText` (password and TOTP read from the password manager in the same script), press Enter with `Input.dispatchKeyEvent`, then type the TOTP when asked.

## Editing the profile

Name, bio, website, avatar and handle are web-only. In the agent's browser profile, put `auth_token` and `ct0` from the working copies into a tab with CDP `Network.setCookie` (domain `.x.com`), then open `/settings/profile` and `/settings/screen_name`; account info asks for the password (`browser fill-secret`). A handle change leaves twr's cookies valid. Posts are deleted with `twr --policy write --apply delete <id>`.
