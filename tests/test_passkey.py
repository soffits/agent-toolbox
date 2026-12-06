from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys
import time

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "skills" / "desktop-browser" / "scripts"
sys.path.insert(0, str(SCRIPTS))

FAKE_BW = '''#!{python}
"""A stand-in for the Bitwarden CLI keeping its vault in a JSON file next to it."""
import base64, json, pathlib, sys, uuid
db_path = pathlib.Path(__file__).with_suffix(".json")
db = json.loads(db_path.read_text()) if db_path.exists() else {{"folders": [], "items": []}}
args = sys.argv[1:]
def payload():
    return json.loads(base64.b64decode(sys.stdin.read()))
out = ""
if args == ["sync"]:
    pass
elif args == ["list", "folders"]:
    out = db["folders"]
elif args[:2] == ["list", "items"]:
    out = [i for i in db["items"] if args[3] in i["name"]]
elif args[:2] == ["create", "folder"]:
    out = {{**payload(), "id": str(uuid.uuid4())}}
    db["folders"].append(out)
elif args[:2] == ["create", "item"]:
    out = {{**payload(), "id": str(uuid.uuid4())}}
    db["items"].append(out)
elif args[:2] == ["edit", "item"]:
    out = payload()
    db["items"] = [out if i["id"] == args[2] else i for i in db["items"]]
else:
    sys.exit("unknown command " + " ".join(args))
db_path.write_text(json.dumps(db))
print(json.dumps(out) if out != "" else "")
'''


def make_home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    bw = tmp_path / "fake-bw"
    bw.write_text(FAKE_BW.format(python=sys.executable))
    bw.chmod(0o755)
    config = tmp_path / "toolbox.toml"
    config.write_text(f'[browser]\npasskey_store = ["{bw}"]\npasskey_folder = "Kit keys"\n')
    monkeypatch.setenv("AGENT_TOOLBOX_CONFIG", str(config))
    return home, bw


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeBrowser:

    def __init__(self, credentials=(), button=(10, 20)):
        self.authenticators: dict[str, list[dict]] = {"existing": list(credentials)}
        self.calls: list[tuple[str, dict]] = []
        self.button = button

    def __call__(self, method, **params):
        self.calls.append((method, params))
        if method == "WebAuthn.addVirtualAuthenticator":
            aid = f"auth{len(self.authenticators)}"
            self.authenticators[aid] = []
            return {"authenticatorId": aid}
        if method == "WebAuthn.addCredential":
            self.authenticators[params["authenticatorId"]].append(params["credential"])
        if method == "WebAuthn.removeCredential":
            creds = self.authenticators[params["authenticatorId"]]
            creds[:] = [c for c in creds if c["credentialId"] != params["credentialId"]]
        if method == "WebAuthn.getCredentials":
            return {"credentials": list(self.authenticators[params["authenticatorId"]])}
        if method == "Runtime.evaluate":
            if "querySelectorAll" in params["expression"]:
                value = list(self.button) if self.button else None
            else:
                value = "/done | ok"
            return {"result": {"value": value}}
        return {}

    def evaluate(self, js):
        return self("Runtime.evaluate", expression=js, returnByValue=True)["result"].get("value")


CRED = {"credentialId": "abc", "rpId": "example.org", "userName": "kit", "privateKey": "SECRET", "signCount": 3,
        "isResidentCredential": True}


def test_store_reads_its_settings_and_round_trips(tmp_path, monkeypatch):
    home, bw = make_home(tmp_path, monkeypatch)
    monkeypatch.chdir(home)
    vault = load_module("passkey_vault")
    store = vault.PasskeyStore.from_config()
    assert store.command == [str(bw)] and store.folder == "Kit keys"

    browser = FakeBrowser([CRED])
    assert store.save(browser, "existing") == ["Passkey - example.org - kit"]
    assert store.save(browser, "existing") == ["Passkey - example.org - kit"]
    db = json.loads(bw.with_suffix(".json").read_text())
    assert [f["name"] for f in db["folders"]] == ["Kit keys"] and len(db["items"]) == 1

    aid = store.load(browser)
    assert browser.authenticators[aid] == [CRED]
    assert ("WebAuthn.enable", {"enableUI": False}) in browser.calls


def test_a_credential_without_user_name_keeps_its_note():
    vault = load_module("passkey_vault")
    existing = {"Passkey - example.org - first": {}}
    assert vault.note_name({"rpId": "example.org"}, existing) == "Passkey - example.org - first"
    assert vault.note_name({"rpId": "other.org"}, existing) == "Passkey - other.org - unknown"


def test_list_prints_names_never_credentials(tmp_path, monkeypatch):
    home, _ = make_home(tmp_path, monkeypatch)
    monkeypatch.chdir(home)
    load_module("passkey_vault").PasskeyStore.from_config().save(FakeBrowser([CRED]), "existing")
    out = subprocess.run([sys.executable, str(SCRIPTS / "passkey_vault.py"), "list"], cwd=home,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "Passkey - example.org - kit" and "SECRET" not in out.stdout


def test_click_raises_sign_count_and_presses_with_real_mouse_events(tmp_path, monkeypatch):
    home, _ = make_home(tmp_path, monkeypatch)
    monkeypatch.chdir(home)
    store = load_module("passkey_vault").PasskeyStore.from_config()
    store.save(FakeBrowser([CRED]), "existing")
    click = load_module("passkey_click")
    browser = FakeBrowser()
    before = int(time.time())
    assert click.press(browser, store, "Use security key", settle=0) == "/done | ok"
    loaded = [c for aid, creds in browser.authenticators.items() if aid != "existing" for c in creds]
    assert len(loaded) == 1 and loaded[0]["signCount"] >= before
    mouse = [p["type"] for m, p in browser.calls if m == "Input.dispatchMouseEvent"]
    assert mouse == ["mousePressed", "mouseReleased"]
    assert '"use security key"' in click.button_js("Use security key")


def test_click_without_the_button_stops(tmp_path, monkeypatch):
    home, _ = make_home(tmp_path, monkeypatch)
    monkeypatch.chdir(home)
    store = load_module("passkey_vault").PasskeyStore.from_config()
    click = load_module("passkey_click")
    browser = FakeBrowser(button=None)
    try:
        click.press(browser, store, "missing", settle=0)
    except LookupError as exc:
        assert "missing" in str(exc)
    else:
        raise AssertionError("expected LookupError")
    assert not [m for m, _ in browser.calls if m == "Input.dispatchMouseEvent"]


def test_scripts_print_usage_without_arguments(tmp_path, monkeypatch):
    home, _ = make_home(tmp_path, monkeypatch)
    for script in ("passkey_click.py", "passkey_vault.py"):
        out = subprocess.run([sys.executable, str(SCRIPTS / script)], cwd=home, capture_output=True, text=True)
        assert out.returncode != 0 and "passkey" in out.stderr.lower(), (script, out.stderr[-300:])
