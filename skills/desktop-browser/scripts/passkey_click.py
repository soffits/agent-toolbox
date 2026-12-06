#!/usr/bin/env python3
"""Sign in with a stored passkey on an open tab: load the vault's passkeys into a virtual authenticator,
raise their signCount to the current unix time, press a button with a real click, print the page after.

usage: passkey_click.py <targetId> "<button text>"      (targetId from `browser.py tabs`)

The authenticator lives only while this process holds the DevTools connection, so loading and clicking
happen in one run. The browser is the one the `[browser] profile_dir` setting names (its DevToolsActivePort); the
passkeys come from passkey_vault.py's store.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_websocket import WebSocket  # noqa: E402
from passkey_vault import PasskeyStore, browser_settings  # noqa: E402

CLICKABLE = "button,a,[role=button],input[type=submit]"
SETTLE_SECONDS = 6


class Page:

    def __init__(self, ws: Any):
        self.ws = ws
        self.counter = 0

    def __call__(self, method: str, **params: Any) -> dict[str, Any]:
        self.counter += 1
        self.ws.send({"id": self.counter, "method": method, "params": params})
        while True:
            message = self.ws.recv(timeout=30)
            if message.get("id") == self.counter:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message["result"]

    def evaluate(self, js: str) -> Any:
        return self("Runtime.evaluate", expression=js, returnByValue=True)["result"].get("value")


def button_js(text: str) -> str:
    return (f"((t) => {{ const e = [...document.querySelectorAll('{CLICKABLE}')].find(x => "
            "(x.innerText || x.value || '').trim().toLowerCase().includes(t) && x.offsetParent); "
            "if (!e) return null; e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect(); "
            f"return [r.x + r.width / 2, r.y + r.height / 2]; }})({json.dumps(text.lower())})")


def press(page: Page, store: PasskeyStore, text: str, settle: float = SETTLE_SECONDS) -> str:
    authenticator = store.load(page)
    for credential in page("WebAuthn.getCredentials", authenticatorId=authenticator)["credentials"]:
        page("WebAuthn.removeCredential", authenticatorId=authenticator, credentialId=credential["credentialId"])
        page("WebAuthn.addCredential", authenticatorId=authenticator,
             credential={**credential, "signCount": int(time.time())})
    box = page.evaluate(button_js(text))
    if not box:
        raise LookupError(f"no visible button with text {text!r}")
    for kind in ("mousePressed", "mouseReleased"):
        page("Input.dispatchMouseEvent", type=kind, x=box[0], y=box[1], button="left", clickCount=1)
    time.sleep(settle)
    return page.evaluate("location.pathname + ' | ' + document.body.innerText.replace(/\\n+/g, ' ').slice(0, 300)")


def main(target: str, text: str) -> int:
    profile_dir = Path(os.path.expanduser(browser_settings().get("profile_dir", "~/.config/chromium")))
    port = (profile_dir / "DevToolsActivePort").read_text().split()[0]
    ws = WebSocket(f"ws://127.0.0.1:{port}/devtools/page/{target}")
    try:
        print(press(Page(ws), PasskeyStore.from_config(), text))
    except LookupError as exc:
        sys.exit(str(exc))
    finally:
        ws.close()
    return 0


if __name__ == "__main__":
    if sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
