#!/usr/bin/env python3
from __future__ import annotations

import getpass
import json
import os
import shlex
import subprocess
import sys
import time
import tomllib
import urllib.request
from pathlib import Path

HELPER = Path(__file__).resolve().parent / "chromium_profiles.mjs"
MAX_AGE = 3 * 3600
READ_ONLY = {"tabs", "snapshot", "get", "read", "screenshot", "console", "errors", "is", "diff", "detach", "close"}
USAGE = """usage: browser.py [--session <id>] <command> [args]

  tabs [--json]                 tabs with their profile, title and origin (targetId first)
  new [<profile>] <url>         open a tab in that profile (default: [browser] agent_profile) and make it
                                the active tab; prints its targetId
  done [targetId...]            close the tabs this session opened with `new` (or the ones named);
                                run it when the task that opened them is finished
  fill-secret <sel|@ref> <item> [password|username|totp]
                                type a secret from a secret command into a field
  detach                        drop agent-browser's attachment (the browser keeps running)
  <agent-browser command>       e.g. tab <targetId>, snapshot, click @e3, fill @e5 text, get title,
                                read, screenshot <file>, eval --stdin, press Enter
                                (agent-browser's guide: `browser.py skills get core`)
                                `cookies clear` is refused: it empties the whole profile

settings, the [browser] table of $AGENT_TOOLBOX_CONFIG (else ~/.config/agent-toolbox/config.toml):
  launcher        command list, called as <launcher> --profile <dir> [url]: starts the browser with a
                  DevTools port on 127.0.0.1 (written to <profile_dir>/DevToolsActivePort) or hands the
                  URL to the running one, in that profile (required to start the browser)
  agent_browser   command of agent-browser (default "agent-browser")
  profile_dir     the browser's user-data dir (default ~/.config/chromium)
  agent_profile   the agent's profile, used by `new <url>` and when starting (default "Default")
  control_check   command list; a non-zero exit means the person holds control, so act later
  secret          command list printing a secret, with {field} (password|username|totp) and {item}
  session_env     environment variable holding the calling session's id (default AGENT_SESSION_ID);
                  --session <id>, then $BROWSER_SESSION, come first
  state_dir       where the opened-tab record lives (default ~/.local/state/agent-toolbox/browser)
  socket_dir      agent-browser's socket dir (default /tmp/agent-browser-<user>)
  passkey_store, passkey_folder   read by passkey_vault.py (its --help)
"""
REFUSED = {("cookies", "clear"): "browser.py: refusing `cookies clear`, which logs the shared profile out of every "
                                 "site; remove one cookie with CDP Network.deleteCookies (name plus domain or url), "
                                 "or put task cookies in a throwaway browser with its own --user-data-dir"}


class BrowserError(RuntimeError):
    pass


def load_settings() -> dict:
    path = Path(os.environ.get("AGENT_TOOLBOX_CONFIG") or "~/.config/agent-toolbox/config.toml").expanduser()
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")).get("browser") or {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise BrowserError(f"cannot read {path}: {exc}") from exc


class Browser:
    def __init__(self, cfg: dict, session: str | None = None):
        self.agent_browser = _cmd(cfg.get("agent_browser", "agent-browser"))
        self.profile_dir = Path(os.path.expanduser(cfg.get("profile_dir", "~/.config/chromium")))
        self.agent_profile = cfg.get("agent_profile", "Default")
        self.launcher = _cmd(cfg["launcher"]) if cfg.get("launcher") else None
        self.control_check = _cmd(cfg["control_check"]) if cfg.get("control_check") else None
        self.secret_cmd = _cmd(cfg["secret"]) if cfg.get("secret") else None
        self.socket_dir = cfg.get("socket_dir") or f"/tmp/agent-browser-{getpass.getuser()}"
        self.opened = Path(os.path.expanduser(cfg.get("state_dir", "~/.local/state/agent-toolbox/browser"))) / "opened-tabs"
        self.session = session or ""
        self.helper = ["node", str(HELPER)]
        self.port: str | None = None

    def live_port(self) -> str | None:
        try:
            port = (self.profile_dir / "DevToolsActivePort").read_text().splitlines()[0].strip()
        except (OSError, IndexError):
            return None
        if not port:
            return None
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2):
                return port
        except OSError:
            return None

    def ensure_running(self) -> str:
        port = self.live_port()
        if port:
            return port
        self.check_control()
        subprocess.Popen([*self.need_launcher(), "--profile", self.agent_profile], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(50):
            port = self.live_port()
            if port:
                return port
            time.sleep(0.2)
        raise BrowserError("the browser started but its DevTools port didn't answer; check the [browser] "
                           "launcher opens a remote-debugging port")

    def need_launcher(self) -> list[str]:
        if not self.launcher:
            raise BrowserError("the toolbox config has no [browser] launcher: a command that starts the browser "
                               "with a DevTools port, called as <launcher> --profile <dir> [url]")
        return self.launcher

    def helper_env(self) -> dict[str, str]:
        return {**os.environ, "CHROMIUM_PROFILE_DIR": str(self.profile_dir),
                "BROWSER_LAUNCHER": json.dumps(self.need_launcher())}

    def check_control(self) -> None:
        if self.control_check:
            code = subprocess.run(self.control_check).returncode
            if code:
                sys.exit(code)

    def records(self) -> list[tuple[str, int, str]]:
        try:
            lines = self.opened.read_text().splitlines()
        except FileNotFoundError:
            return []
        out = []
        for line in lines:
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                out.append((parts[0], int(parts[1]), parts[2] if len(parts) > 2 else ""))
        return out

    def record(self, target: str) -> None:
        self.opened.parent.mkdir(parents=True, exist_ok=True)
        with self.opened.open("a") as fh:
            fh.write(f"{target} {int(time.time())} {self.session}\n")

    def close_recorded(self, older_than: int | None, targets: list[str] | None = None) -> int:
        now = int(time.time())
        keep, closed = [], 0
        for target, ts, owner in self.records():
            if targets:
                wanted = target in targets
            elif older_than is not None:
                wanted = now - ts >= older_than
            else:
                wanted = owner == self.session
            if not wanted:
                keep.append(f"{target} {ts} {owner}".rstrip())
                continue
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/close/{target}", timeout=3):
                    closed += 1
            except OSError:
                pass
        if self.opened.exists():
            self.opened.write_text("".join(line + "\n" for line in keep))
        return closed

    def ab(self, *args: str, **kw) -> subprocess.CompletedProcess:
        return subprocess.run([*self.agent_browser, "--cdp", str(self.port), *args], **kw)

    def run(self, argv: list[str]) -> int:
        cmd = argv[0] if argv else ""
        if cmd in ("", "-h", "--help", "help"):
            print(USAGE, end="")
            return 0
        if tuple(argv[:2]) in REFUSED:
            print(REFUSED[tuple(argv[:2])], file=sys.stderr)
            return 2
        if cmd in ("skills", "--version"):
            return subprocess.run([*self.agent_browser, *argv]).returncode
        os.makedirs(self.socket_dir, mode=0o700, exist_ok=True)
        os.environ.setdefault("AGENT_BROWSER_SOCKET_DIR", self.socket_dir)
        read_only = cmd in READ_ONLY or (cmd == "tab" and (len(argv) == 1 or argv[1] == "list"))
        if not read_only:
            self.check_control()
        if cmd in ("detach", "close", "done") and not self.live_port():
            return 0
        self.port = self.ensure_running()
        if cmd == "tabs":
            return subprocess.run([*self.helper, "tabs", *argv[1:]], env=self.helper_env()).returncode
        if cmd == "new":
            if len(argv) not in (2, 3):
                print('usage: browser.py new [<profile>] <url>', file=sys.stderr)
                return 2
            profile, url = (argv[1], argv[2]) if len(argv) == 3 else (self.agent_profile, argv[1])
            self.close_recorded(MAX_AGE)
            r = subprocess.run([*self.helper, "new", profile, url], capture_output=True, text=True,
                               env=self.helper_env())
            if r.returncode:
                sys.stderr.write(r.stderr)
                return r.returncode
            target = r.stdout.strip()
            self.record(target)
            self.ab("tab", target, stdout=subprocess.DEVNULL)
            print(target)
            return 0
        if cmd == "done":
            n = self.close_recorded(None, argv[1:] or None)
            print(f"browser: closed {n} tab(s) this session opened")
            subprocess.run([*self.agent_browser, "close"], capture_output=True)
            return 0
        if cmd in ("detach", "close"):
            return subprocess.run([*self.agent_browser, "close"]).returncode
        if cmd == "fill-secret":
            return self.fill_secret(argv[1:])
        return self.ab(*argv).returncode

    def fill_secret(self, args: list[str]) -> int:
        if len(args) < 2 or (len(args) > 2 and args[2] not in ("password", "username", "totp")):
            print("usage: browser.py fill-secret <selector|@ref> <item> [password|username|totp]",
                  file=sys.stderr)
            return 2
        if not self.secret_cmd:
            raise BrowserError("the toolbox config has no [browser] secret command (a list with {field} and {item})")
        sel, item = args[0], args[1]
        field = args[2] if len(args) > 2 else "password"
        cmd = [part.replace("{field}", field).replace("{item}", item) for part in self.secret_cmd]
        got = subprocess.run(cmd, capture_output=True, text=True)
        secret = got.stdout.removesuffix("\n")
        if got.returncode or not secret:
            print(f"browser: the secret command found no {field} for that item", file=sys.stderr)
            return 1
        batch = json.dumps([["focus", sel], ["keyboard", "inserttext", secret]])
        self.ab("batch", "--bail", "--json", input=batch, text=True, stdout=subprocess.DEVNULL)
        value = self.ab("get", "value", sel, capture_output=True, text=True).stdout.rstrip("\n")
        print("filled, length", len(value))
        return 0


def _cmd(value: str | list[str]) -> list[str]:
    parts = shlex.split(value) if isinstance(value, str) else [str(v) for v in value]
    return [os.path.expanduser(parts[0]), *parts[1:]] if parts else parts


def main(argv: list[str]) -> int:
    session = os.environ.get("BROWSER_SESSION")
    if argv[:1] == ["--session"] and len(argv) >= 2:
        session, argv = argv[1], argv[2:]
    try:
        cfg = load_settings()
        session = session or os.environ.get(cfg.get("session_env") or "AGENT_SESSION_ID") or None
        return Browser(cfg, session).run(argv)
    except BrowserError as exc:
        print(f"browser.py: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
