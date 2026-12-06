#!/usr/bin/env python3
"""Keep an agent's WebAuthn passkeys in a Bitwarden vault and load them into the browser's
virtual authenticator, so a site's passkey sign-in works on the shared browser with no device.

Each passkey is a secure note named "Passkey - <rpId> - <userName>" in one vault folder, with the
credential JSON (Chromium's DevTools `WebAuthn.Credential`) in the hidden field `credential`.
Settings in the `[browser]` table of the toolbox config file ($AGENT_TOOLBOX_CONFIG, else
~/.config/agent-toolbox/config.toml):
  passkey_store   command list of a Bitwarden CLI (`bw`, or a wrapper that unlocks on demand), default ["bw"]
  passkey_folder  the vault folder, default "Passkeys"
Nothing secret is printed.

Library use, with `cdp(method, **params)` sending one DevTools command to a page and returning its result
(passkey_click.py has one):
    store = PasskeyStore.from_config()
    store.save(cdp, authenticator_id)       # browser -> vault, after registering a passkey
    authenticator_id = store.load(cdp)      # a new authenticator holding every stored passkey
Command line: passkey_vault.py list         (names of the stored passkeys)
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any, Callable


def browser_settings() -> dict[str, Any]:
    path = Path(os.environ.get("AGENT_TOOLBOX_CONFIG") or "~/.config/agent-toolbox/config.toml").expanduser()
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")).get("browser") or {}
    except (OSError, ValueError):
        return {}


PREFIX = "Passkey - "
AUTHENTICATOR_OPTIONS = {
    "protocol": "ctap2",
    "ctap2Version": "ctap2_1",
    "transport": "internal",
    "hasResidentKey": True,
    "hasUserVerification": True,
    "isUserVerified": True,
    "automaticPresenceSimulation": True,
}

Cdp = Callable[..., dict[str, Any]]


class PasskeyStore:
    def __init__(self, command: list[str], folder: str):
        self.command = command
        self.folder = folder

    @classmethod
    def from_config(cls) -> "PasskeyStore":
        cfg = browser_settings()
        command = cfg.get("passkey_store", ["bw"])
        command = command.split() if isinstance(command, str) else [str(part) for part in command]
        return cls([os.path.expanduser(command[0]), *command[1:]], cfg.get("passkey_folder", "Passkeys"))

    def bw(self, *args: str, payload: Any = None) -> str:
        stdin = base64.b64encode(json.dumps(payload).encode()).decode() if payload is not None else None
        done = subprocess.run([*self.command, *args], input=stdin, capture_output=True, text=True, timeout=120)
        if done.returncode != 0:
            raise RuntimeError(f"bw {args[0]} failed: {done.stderr.strip()[:300]}")
        return done.stdout

    def folder_id(self) -> str:
        folders = json.loads(self.bw("list", "folders"))
        found = next((f["id"] for f in folders if f["name"] == self.folder), None)
        return found or json.loads(self.bw("create", "folder", payload={"name": self.folder}))["id"]

    def items(self) -> dict[str, dict[str, Any]]:
        items = json.loads(self.bw("list", "items", "--search", PREFIX))
        return {i["name"]: i for i in items if i["name"].startswith(PREFIX) and i.get("type") == 2}

    def save(self, cdp: Cdp, authenticator_id: str) -> list[str]:
        self.bw("sync")
        creds = cdp("WebAuthn.getCredentials", authenticatorId=authenticator_id)["credentials"]
        existing = self.items()
        folder = self.folder_id()
        saved = []
        for cred in creds:
            name = note_name(cred, existing)
            fields = [{"name": "rpId", "value": cred["rpId"], "type": 0},
                      {"name": "userName", "value": cred.get("userName") or "", "type": 0},
                      {"name": "credential", "value": json.dumps(cred, separators=(",", ":")), "type": 1}]
            if name in existing:
                item = existing[name]
                item["fields"] = fields
                self.bw("edit", "item", item["id"], payload=item)
            else:
                self.bw("create", "item", payload={
                    "type": 2, "secureNote": {"type": 0}, "name": name, "folderId": folder, "fields": fields,
                    "notes": "Chromium virtual-authenticator credential, loaded by skill desktop-browser "
                             "scripts/passkey_vault.py."})
            saved.append(name)
        return saved

    def load(self, cdp: Cdp) -> str:
        self.bw("sync")
        cdp("WebAuthn.enable", enableUI=False)
        aid = cdp("WebAuthn.addVirtualAuthenticator", options=AUTHENTICATOR_OPTIONS)["authenticatorId"]
        for item in self.items().values():
            blob = field(item, "credential")
            if blob:
                cdp("WebAuthn.addCredential", authenticatorId=aid, credential=json.loads(blob))
        return aid


def field(item: dict[str, Any], name: str) -> str | None:
    return next((f["value"] for f in item.get("fields") or [] if f["name"] == name), None)


def note_name(cred: dict[str, Any], existing: dict[str, Any] | list[str] = ()) -> str:
    if not cred.get("userName"):
        same_site = [n for n in existing if n.startswith(f"{PREFIX}{cred['rpId']} - ")]
        if len(same_site) == 1:
            return same_site[0]
    return f"{PREFIX}{cred['rpId']} - {cred.get('userName') or 'unknown'}"


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        print("\n".join(sorted(PasskeyStore.from_config().items())))
    elif sys.argv[1:] in (["-h"], ["--help"], ["help"]):
        print(__doc__)
    else:
        sys.exit(__doc__)
