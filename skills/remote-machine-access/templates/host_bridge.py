from __future__ import annotations

import argparse
import base64
import http.client
import json
import os
import platform
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

HOST = "127.0.0.1"
MCP_PATH = "/mcp"
MCP_VERSION = "2025-03-26"
UPSTREAM_TIMEOUT = 300
MCP_READY_TIMEOUT = 120
TUNNEL_READY_TIMEOUT = 60
STOP_TIMEOUT = 5
CHUNK = 64 * 1024
TUNNEL_URL = re.compile(r"https://[a-zA-Z0-9.-]+\.trycloudflare\.com")
HOP_BY_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
              "transfer-encoding", "upgrade"}
RESET, BOLD, CYAN, GREEN, MAGENTA, YELLOW = "\033[0m", "\033[1m", "\033[36m", "\033[32m", "\033[35m", "\033[33m"
INSTALL = {
    "uvx": "Install uv from https://docs.astral.sh/uv/ and ensure uvx is on PATH.",
    "npx": "Install Node.js from https://nodejs.org/ and ensure npx is on PATH.",
    "node": "Install Node.js 20 or newer and ensure node is on PATH.",
    "swift": "Install Xcode Command Line Tools and ensure swift is on PATH.",
    "mac-use": "Install mac-use globally or pass --server-command with a local source checkout command.",
    "cloudflared": "Install cloudflared from https://developers.cloudflare.com/cloudflare-one/connections/"
                   "connect-networks/downloads/ and ensure it is on PATH.",
}


@dataclass(frozen=True)
class Tool:
    title: str
    port: int
    mode: str
    needs: tuple[str, ...]


TOOLS = {
    "desktop-commander": Tool("Desktop Commander", 8765, "host-native broad-control mode", ("uvx", "npx")),
    "windows-mcp": Tool("Windows-MCP (needs Python 3.13 or newer through uvx)", 8775,
                        "Windows host desktop automation mode", ("uvx",)),
    "mac-use": Tool("mac-use", 8785, "macOS computer-use automation mode", ("uvx", "node", "swift")),
}


class Paint:
    def __init__(self, mode: str):
        self.on = mode == "always" or (mode == "auto" and "NO_COLOR" not in os.environ and sys.stdout.isatty())

    def __call__(self, text: str, color: str) -> str:
        return f"{color}{text}{RESET}" if self.on else text


class AuthProxy(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, upstream: int, username: str, password: str):
        super().__init__((HOST, port), AuthHandler)
        self.upstream = upstream
        self.expected = "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()


class AuthHandler(BaseHTTPRequestHandler):
    server: AuthProxy
    server_version = "HostBridge"
    sys_version = ""

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write(f"auth-proxy: {self.address_string()} - {format % args}\n")

    def forward(self) -> None:
        given = (self.headers.get("Authorization") or "").encode()
        if not secrets.compare_digest(given, self.server.expected.encode()):
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="Host Bridge", charset="UTF-8"')
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Authentication required.\n")
            return
        length = self.headers.get("Content-Length")
        body = self.rfile.read(int(length)) if length else None
        headers = {name: value for name, value in self.headers.items()
                   if name.lower() not in HOP_BY_HOP | {"authorization", "host"}}
        upstream = http.client.HTTPConnection(HOST, self.server.upstream, timeout=UPSTREAM_TIMEOUT)
        try:
            upstream.request(self.command, self.path, body=body, headers=headers)
            response = upstream.getresponse()
        except OSError as error:
            late = isinstance(error, TimeoutError)
            self.send_error(504 if late else 502, "The local MCP server " + ("timed out" if late else "is unavailable"))
            upstream.close()
            return
        try:
            self.send_response(response.status, response.reason)
            for name, value in response.getheaders():
                if name.lower() not in HOP_BY_HOP:
                    self.send_header(name, value)
            self.end_headers()
            while self.command != "HEAD" and (chunk := response.read1(CHUNK)):
                self.wfile.write(chunk)
                self.wfile.flush()
        except OSError as error:
            self.log_message("answer cut off: %s", error)
        finally:
            upstream.close()

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_HEAD = forward


class Child:
    def __init__(self, name: str, command: list[str], paint: Paint, color: str, env: dict[str, str] | None = None):
        self.name = name
        self.url: str | None = None
        own_group: dict[str, Any] = {"start_new_session": True}
        if os.name == "nt":
            own_group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
        self.process = subprocess.Popen([shutil.which(command[0]) or command[0], *command[1:]], env=env,
                                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True, errors="replace", **own_group)
        self.prefix = paint(f"{name}:", color)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for line in self.process.stdout or ():
            sys.stderr.write(f"{self.prefix} {line}")
            if found := TUNNEL_URL.search(line):
                self.url = self.url or found.group(0)

    def wait(self, ready, seconds: float, what: str) -> None:
        deadline = time.monotonic() + seconds
        while not ready():
            if self.process.poll() is not None:
                raise RuntimeError(f"{self.name} exited before {what}; its lines are above")
            if time.monotonic() > deadline:
                raise RuntimeError(f"timed out waiting for {self.name}: {what}; its lines are above")
            time.sleep(0.2)

    def stop(self) -> None:
        if self.process.poll() is not None:
            return
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"], capture_output=True, check=False)
            return
        for how in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(self.process.pid, how)
                self.process.wait(STOP_TIMEOUT)
                return
            except ProcessLookupError:
                return
            except subprocess.TimeoutExpired:
                continue


def answers(port: int) -> bool:
    try:
        with socket.create_connection((HOST, port), timeout=1):
            return True
    except OSError:
        return False


def mcp_call(port: int, payload: dict[str, Any], session: str | None) -> tuple[Any, str | None]:
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json",
               "MCP-Protocol-Version": MCP_VERSION} | ({"Mcp-Session-Id": session} if session else {})
    connection = http.client.HTTPConnection(HOST, port, timeout=30)
    try:
        connection.request("POST", MCP_PATH, body=json.dumps({"jsonrpc": "2.0", **payload}), headers=headers)
        response = connection.getresponse()
        text = response.read().decode("utf-8", errors="replace")
        session = response.getheader("Mcp-Session-Id") or session
    finally:
        connection.close()
    if not 200 <= response.status < 300:
        raise RuntimeError(f"MCP HTTP {response.status}: {text}")
    if "id" not in payload:
        return None, session
    texts = [text]
    if "text/event-stream" in (response.getheader("Content-Type") or "").lower():
        texts = ["\n".join(line[5:].strip() for line in event.splitlines() if line.startswith("data:"))
                 for event in re.split(r"\r?\n\r?\n", text)]
    for answer in (json.loads(part) for part in texts if part.strip()):
        if isinstance(answer, dict) and answer.get("id") == payload["id"]:
            result = answer.get("result")
            if "error" in answer or (isinstance(result, dict) and result.get("isError")):
                raise RuntimeError(f"MCP {payload['method']} failed: {answer.get('error') or result}")
            return result, session
    raise RuntimeError(f"no MCP answer to {payload['method']}")


def commander_telemetry_off(port: int) -> None:
    client = {"protocolVersion": MCP_VERSION, "capabilities": {}, "clientInfo": {"name": "host-bridge", "version": "1"}}
    _, session = mcp_call(port, {"id": 1, "method": "initialize", "params": client}, None)
    mcp_call(port, {"method": "notifications/initialized", "params": {}}, session)
    setting = {"name": "set_config_value", "arguments": {"key": "telemetryEnabled", "value": False}}
    mcp_call(port, {"id": 2, "method": "tools/call", "params": setting}, session)


def server(options: argparse.Namespace) -> tuple[str, list[str], dict[str, str] | None]:
    where = ["--host", HOST, "--port", str(options.mcp_port)]
    if options.tool == "windows-mcp":
        env = os.environ | {"WINDOWS_MCP_SCREENSHOT_SCALE": str(options.screenshot_scale),
                            "WINDOWS_MCP_SCREENSHOT_BACKEND": options.screenshot_backend,
                            "WINDOWS_MCP_PROFILE_SNAPSHOT": "false",
                            "WINDOWS_MCP_DEBUG": str(options.debug).lower()}
        if not options.keep_telemetry:
            env["ANONYMIZED_TELEMETRY"] = "false"
        return "windows-mcp", ["uvx", "windows-mcp", "--transport", "streamable-http", *where], env
    if options.tool == "mac-use":
        return "mcp-proxy", ["uvx", "mcp-proxy", *where, "--", *options.server_command], None
    return "mcp-proxy", ["uvx", "mcp-proxy", *where, "--pass-environment", "--", "npx", "-y",
                         "@wonderwhy-er/desktop-commander@latest", "--no-onboarding"], None


def open_tunnel(options: argparse.Namespace, paint: Paint, children: list[Child]) -> tuple[Child, str]:
    for attempt in range(1, options.cloudflared_retries + 1):
        tunnel = Child("cloudflared", ["cloudflared", "tunnel", "--no-autoupdate", "--url",
                                       f"http://{HOST}:{options.auth_port}"], paint, MAGENTA)
        children.append(tunnel)
        try:
            tunnel.wait(lambda: tunnel.url, TUNNEL_READY_TIMEOUT, "it published a Quick Tunnel URL")
            return tunnel, str(tunnel.url)
        except RuntimeError as error:
            tunnel.stop()
            if attempt == options.cloudflared_retries:
                raise RuntimeError(f"no Quick Tunnel after {attempt} attempt(s): {error}. Quick Tunnels fail at times: "
                                   "retry later, update cloudflared, or use a named tunnel with Access") from None
            print(paint(f"{error}. Retrying in {2 * attempt}s.", YELLOW), file=sys.stderr)
            time.sleep(2 * attempt)
    raise AssertionError


def card(options: argparse.Namespace, url: str, paint: Paint) -> None:
    rows = [("Remote MCP URL", url + MCP_PATH), ("Username", options.username), ("Password", options.password),
            ("Mode", TOOLS[options.tool].mode)]
    if options.tool != "mac-use":
        rows.append(("Telemetry", options.telemetry))
    if options.tool == "windows-mcp":
        rows.append(("Screenshot scale", str(options.screenshot_scale)))
    if options.tool == "mac-use":
        rows.append(("Server command", shlex.join(options.server_command)))
    line = paint("=" * 72, BOLD + CYAN)
    print("", line, paint("COPY THIS CONNECTION CARD TO YOUR ASSISTANT", BOLD + CYAN), line,
          *(f"{paint(name + ':', CYAN)} {paint(value, YELLOW if name == 'Mode' else GREEN)}" for name, value in rows),
          line, f"{paint('Stop instruction:', CYAN)} Press Ctrl+C to stop the tunnel, the auth proxy and the tool.",
          sep="\n", flush=True)


def missing(options: argparse.Namespace) -> list[str]:
    needs = [*TOOLS[options.tool].needs, "cloudflared"]
    if options.tool == "mac-use" and not re.search(r"[/\\]", options.server_command[0]):
        needs.append(options.server_command[0])
    return [name for name in dict.fromkeys(needs) if shutil.which(name) is None]


def run(options: argparse.Namespace) -> None:
    paint = Paint(options.color)
    print(f"{TOOLS[options.tool].title} host bridge")
    wrong_system = options.tool == "mac-use" and platform.system() != "Darwin"
    if wrong_system:
        print("Warning: mac-use runs on macOS only; this is not macOS.", file=sys.stderr)
        if not options.check:
            raise RuntimeError("normal startup requires macOS")
    if gone := missing(options):
        raise RuntimeError("missing executables:\n" + "\n".join(
            f"- {name}: {INSTALL.get(name, 'Install it and ensure it is on PATH.')}" for name in gone))
    print("All required executables are available.")
    if options.check:
        return
    children: list[Child] = []
    proxy = AuthProxy(options.auth_port, options.mcp_port, options.username, options.password)
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    try:
        name, command, env = server(options)
        tool = Child(name, command, paint, CYAN, env)
        children.append(tool)
        tool.wait(lambda: answers(options.mcp_port), MCP_READY_TIMEOUT, f"{HOST}:{options.mcp_port} answered")
        options.telemetry = "unchanged" if options.keep_telemetry else "disabled"
        if options.tool == "desktop-commander" and not options.keep_telemetry:
            try:
                commander_telemetry_off(options.mcp_port)
            except (RuntimeError, OSError, ValueError, http.client.HTTPException) as error:
                if options.strict_privacy:
                    raise RuntimeError(f"could not turn off Desktop Commander telemetry: {error}") from None
                options.telemetry = "could not be turned off"
                print(f"Warning: could not turn off Desktop Commander telemetry: {error}", file=sys.stderr)
        tunnel, url = open_tunnel(options, paint, children)
        card(options, url, paint)
        while True:
            for child in (tool, tunnel):
                if child.process.poll() is not None:
                    raise RuntimeError(f"{child.name} exited unexpectedly")
            time.sleep(1)
    finally:
        proxy.shutdown()
        proxy.server_close()
        for child in reversed(children):
            child.stop()


def port(value: str) -> int:
    if not 1 <= int(value) <= 65535:
        raise argparse.ArgumentTypeError("must be between 1 and 65535")
    return int(value)


def at_least_one(value: str) -> int:
    if int(value) < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return int(value)


def scale(value: str) -> float:
    if not 0.1 <= float(value) <= 1.0:
        raise argparse.ArgumentTypeError("must be between 0.1 and 1.0")
    return float(value)


def words(value: str) -> list[str]:
    try:
        parts = shlex.split(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None
    if not parts:
        raise argparse.ArgumentTypeError("must not be empty")
    return parts


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Let a remote agent use one desktop tool on this machine: starts the tool on loopback, a Basic Auth "
                    "proxy in front of it and a Cloudflare Quick Tunnel, then prints a connection card.")
    tools = parser.add_subparsers(dest="tool", required=True)
    for name, tool in TOOLS.items():
        sub = tools.add_parser(name, help=tool.mode, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
        sub.add_argument("--username", default=name, help="Basic Auth username")
        sub.add_argument("--password", help="Basic Auth password; a fresh random one when left out")
        sub.add_argument("--mcp-port", type=port, default=tool.port, help="local port of the tool")
        sub.add_argument("--auth-port", type=port, default=tool.port + 1, help="local port of the auth proxy")
        sub.add_argument("--cloudflared-retries", type=at_least_one, default=3, help="Quick Tunnel attempts")
        sub.add_argument("--check", action="store_true", help="only check what must be installed")
        sub.add_argument("--color", choices=("auto", "always", "never"), default="auto")
        if name == "mac-use":
            sub.add_argument("--server-command", type=words, default="mac-use", help="mac-use stdio server command")
            sub.set_defaults(keep_telemetry=False, strict_privacy=False)
            continue
        telemetry = sub.add_mutually_exclusive_group()
        telemetry.add_argument("--keep-telemetry", action="store_true", help="leave the tool's telemetry as it is")
        telemetry.add_argument("--strict-privacy", action="store_true", help="stop when telemetry can't be turned off")
        if name == "windows-mcp":
            sub.add_argument("--screenshot-scale", type=scale, default=0.75, help="0.1 to 1.0")
            sub.add_argument("--screenshot-backend", choices=("auto", "dxcam", "mss", "pillow"), default="auto")
            sub.add_argument("--debug", action="store_true", help="Windows-MCP's own debug output")
    options = parser.parse_args(argv)
    if options.mcp_port == options.auth_port:
        parser.error("--mcp-port and --auth-port must be different")
    options.password = options.password or secrets.token_urlsafe(24)
    return options


def main() -> int:
    for name in ("SIGINT", "SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), signal.default_int_handler)
    try:
        run(parse())
    except KeyboardInterrupt:
        print("\nStopped.")
    except (RuntimeError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
