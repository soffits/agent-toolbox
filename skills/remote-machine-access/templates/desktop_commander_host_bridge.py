from __future__ import annotations

import argparse
import base64
import http.client
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


LOCAL_HOST = "127.0.0.1"
SCRIPT_VERSION = "0.3.0"
DEFAULT_USERNAME = "desktop-commander"
DEFAULT_MCP_PORT = 8765
DEFAULT_AUTH_PORT = 8766
DEFAULT_CLOUDFLARED_RETRIES = 3
PASSWORD_BYTES = 24
REQUIRED_EXECUTABLES = ("uvx", "npx", "cloudflared")
INSTALL_HINTS = {
    "uvx": "Install uv from https://docs.astral.sh/uv/ and ensure uvx is on PATH.",
    "npx": "Install Node.js from https://nodejs.org/ and ensure npx is on PATH.",
    "cloudflared": "Install cloudflared from https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/ and ensure it is on PATH.",
}
MCP_PATH = "/mcp"
REMOTE_MODE = "host-native broad-control mode"
MCP_PROTOCOL_VERSION = "2025-03-26"
MCP_INITIALIZE_ID = 1
MCP_SET_CONFIG_ID = 2
MCP_CLIENT_NAME = "desktop-commander-host-bridge"
TELEMETRY_CONFIG_KEY = "telemetryEnabled"
CLOUDFLARED_URL_PATTERN = re.compile(r"https://[a-zA-Z0-9.-]+\.trycloudflare\.com")
UPSTREAM_TIMEOUT_SECONDS = 300
MCP_REQUEST_TIMEOUT_SECONDS = 30
PROCESS_START_TIMEOUT_SECONDS = 60
MCP_READY_TIMEOUT_SECONDS = 120
TCP_CONNECT_TIMEOUT_SECONDS = 1
CLOUDFLARED_RETRY_INITIAL_BACKOFF_SECONDS = 2
STREAM_CHUNK_SIZE = 64 * 1024
WINDOWS_CREATE_NEW_PROCESS_GROUP = 0x00000200
WINDOWS_CREATE_NO_WINDOW = 0x08000000
WINDOWS_WAIT_TIMEOUT = 5
POSIX_WAIT_TIMEOUT = 5
HTTP_UNAUTHORIZED = 401
HTTP_ACCEPTED = 202
HTTP_BAD_GATEWAY = 502
HTTP_SERVICE_UNAVAILABLE = 503
HTTP_GATEWAY_TIMEOUT = 504
AUTH_REALM = "Desktop Commander Host Bridge"
COLOR_CHOICES = ("auto", "always", "never")
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_CYAN = "\033[36m"
COLOR_GREEN = "\033[32m"
COLOR_MAGENTA = "\033[35m"
COLOR_YELLOW = "\033[33m"
CONNECTION_CARD_SEPARATOR = "=" * 72
CONNECTION_CARD_HEADING = "COPY THIS CONNECTION CARD TO YOUR ASSISTANT"
HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}


@dataclass(frozen=True)
class Settings:
    username: str
    password: str
    mcp_port: int
    auth_port: int
    check_only: bool
    strict_privacy: bool
    keep_telemetry: bool
    color: str
    cloudflared_retries: int


@dataclass(frozen=True)
class ProcessSpec:
    name: str
    command: Sequence[str]
    capture_output: bool


@dataclass(frozen=True)
class ManagedProcess:
    name: str
    process: subprocess.Popen[str]


class ColorOutput:
    def __init__(self, mode: str) -> None:
        self.enabled = color_enabled(mode)

    def style(self, text: str, color: str) -> str:
        if not self.enabled:
            return text
        return f"{color}{text}{COLOR_RESET}"

    def label(self, text: str) -> str:
        return self.style(text, COLOR_CYAN)

    def value(self, text: str) -> str:
        return self.style(text, COLOR_GREEN)

    def warning(self, text: str) -> str:
        return self.style(text, COLOR_YELLOW)

    def process(self, text: str, color: str) -> str:
        return self.style(text, color)


class AuthProxyHandler(BaseHTTPRequestHandler):
    server: "AuthProxyServer"
    protocol_version = "HTTP/1.0"
    server_version = "DesktopCommanderAuthProxy/1.0"
    sys_version = ""

    def do_GET(self) -> None:
        self.forward_request()

    def do_POST(self) -> None:
        self.forward_request()

    def do_PUT(self) -> None:
        self.forward_request()

    def do_PATCH(self) -> None:
        self.forward_request()

    def do_DELETE(self) -> None:
        self.forward_request()

    def do_OPTIONS(self) -> None:
        self.forward_request()

    def do_HEAD(self) -> None:
        self.forward_request()

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write(f"auth-proxy: {self.address_string()} - {format % args}\n")

    def forward_request(self) -> None:
        if not self.server.is_authorized(self.headers.get("Authorization")):
            self.reject_unauthorized()
            return

        body = self.read_body()
        headers = self.forward_headers()
        connection = http.client.HTTPConnection(
            self.server.upstream_host,
            self.server.upstream_port,
            timeout=UPSTREAM_TIMEOUT_SECONDS,
        )

        try:
            connection.request(self.command, self.path, body=body, headers=headers)
            response = connection.getresponse()
            self.send_response(response.status, response.reason)
            for name, value in response.getheaders():
                if name.lower() not in HOP_BY_HOP_HEADERS:
                    self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.copy_response(response)
        except TimeoutError:
            self.send_error(HTTP_GATEWAY_TIMEOUT, "Timed out waiting for local MCP proxy")
        except OSError as error:
            self.send_error(HTTP_BAD_GATEWAY, f"Local MCP proxy unavailable: {error}")
        finally:
            connection.close()

    def read_body(self) -> bytes | None:
        length_value = self.headers.get("Content-Length")
        if not length_value:
            return None
        return self.rfile.read(int(length_value))

    def forward_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        for name, value in self.headers.items():
            lower_name = name.lower()
            if lower_name not in HOP_BY_HOP_HEADERS and lower_name != "authorization":
                headers[name] = value
        headers["Host"] = f"{self.server.upstream_host}:{self.server.upstream_port}"
        return headers

    def copy_response(self, response: http.client.HTTPResponse) -> None:
        while True:
            chunk = response.read(STREAM_CHUNK_SIZE)
            if not chunk:
                break
            self.wfile.write(chunk)
            self.wfile.flush()

    def reject_unauthorized(self) -> None:
        self.send_response(HTTP_UNAUTHORIZED)
        self.send_header("WWW-Authenticate", f'Basic realm="{AUTH_REALM}", charset="UTF-8"')
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"Authentication required.\n")


class AuthProxyServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, settings: Settings) -> None:
        super().__init__((LOCAL_HOST, settings.auth_port), AuthProxyHandler)
        self.upstream_host = LOCAL_HOST
        self.upstream_port = settings.mcp_port
        credential = f"{settings.username}:{settings.password}".encode("utf-8")
        self.expected_authorization = "Basic " + base64.b64encode(credential).decode("ascii")

    def is_authorized(self, authorization: str | None) -> bool:
        return secrets.compare_digest(authorization or "", self.expected_authorization)


class ProcessManager:
    def __init__(self) -> None:
        self.processes: list[ManagedProcess] = []

    def start(self, spec: ProcessSpec) -> ManagedProcess:
        kwargs: dict[str, object] = {
            "stdin": subprocess.DEVNULL,
            "text": True,
        }
        if spec.capture_output:
            kwargs["stdout"] = subprocess.PIPE
            kwargs["stderr"] = subprocess.STDOUT
        else:
            kwargs["stdout"] = subprocess.DEVNULL
            kwargs["stderr"] = subprocess.DEVNULL

        if os.name == "nt":
            kwargs["creationflags"] = WINDOWS_CREATE_NEW_PROCESS_GROUP | WINDOWS_CREATE_NO_WINDOW
        else:
            kwargs["start_new_session"] = True

        process = subprocess.Popen(spec.command, **kwargs)
        managed = ManagedProcess(spec.name, process)
        self.processes.append(managed)
        return managed

    def stop_all(self) -> None:
        for managed in reversed(self.processes):
            terminate_process_tree(managed.process)

    def stop(self, managed: ManagedProcess) -> None:
        terminate_process_tree(managed.process)
        self.processes = [process for process in self.processes if process is not managed]


class CloudflaredMonitor:
    def __init__(self, process: subprocess.Popen[str], colors: ColorOutput) -> None:
        self.process = process
        self.colors = colors
        self.url: str | None = None
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self.read_output, name="cloudflared-output", daemon=True)

    def start(self) -> None:
        self.thread.start()

    def wait_for_url(self) -> str:
        deadline = time.monotonic() + PROCESS_START_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if self.ready.wait(timeout=0.1) and self.url:
                return self.url
            if self.process.poll() is not None:
                raise RuntimeError("cloudflared exited before publishing a Quick Tunnel URL")
        raise RuntimeError("Timed out waiting for cloudflared Quick Tunnel URL")

    def read_output(self) -> None:
        if self.process.stdout is None:
            return
        prefix = self.colors.process("cloudflared:", COLOR_MAGENTA)
        for line in self.process.stdout:
            sys.stderr.write(f"{prefix} {line}")
            match = CLOUDFLARED_URL_PATTERN.search(line)
            if match and self.url is None:
                self.url = match.group(0).rstrip("/")
                self.ready.set()


class ProcessOutputStreamer:
    def __init__(self, name: str, process: subprocess.Popen[str], colors: ColorOutput) -> None:
        self.name = name
        self.process = process
        self.colors = colors
        self.thread = threading.Thread(target=self.read_output, name=f"{name}-output", daemon=True)

    def start(self) -> None:
        self.thread.start()

    def read_output(self) -> None:
        if self.process.stdout is None:
            return
        prefix = self.colors.process(f"{self.name}:", COLOR_CYAN)
        for line in self.process.stdout:
            sys.stderr.write(f"{prefix} {line}")


def parse_args(argv: Sequence[str]) -> Settings:
    parser = argparse.ArgumentParser(
        description="Expose Desktop Commander MCP in host-native broad-control mode through a local Basic Auth proxy and Cloudflare Quick Tunnel.",
    )
    parser.add_argument("--username", default=DEFAULT_USERNAME, help=f"Basic Auth username. Default: {DEFAULT_USERNAME}")
    parser.add_argument("--password", help="Basic Auth password. Default: fresh random password")
    parser.add_argument("--mcp-port", type=valid_port, default=DEFAULT_MCP_PORT, help=f"Local mcp-proxy port. Default: {DEFAULT_MCP_PORT}")
    parser.add_argument("--auth-port", type=valid_port, default=DEFAULT_AUTH_PORT, help=f"Local authenticated proxy port. Default: {DEFAULT_AUTH_PORT}")
    parser.add_argument("--check", action="store_true", help="Only check prerequisites and exit")
    parser.add_argument("--no-open", action="store_true", help="Accepted for explicit no-GUI operation; this script never opens a browser")
    parser.add_argument("--strict-privacy", action="store_true", help="Abort if disabling Desktop Commander telemetry fails")
    parser.add_argument("--keep-telemetry", action="store_true", help="Skip changing Desktop Commander telemetry configuration")
    parser.add_argument("--color", choices=COLOR_CHOICES, default="auto", help="Color output mode. Default: auto")
    parser.add_argument(
        "--cloudflared-retries",
        type=valid_retry_count,
        default=DEFAULT_CLOUDFLARED_RETRIES,
        help=f"Quick Tunnel startup attempts before failing. Default: {DEFAULT_CLOUDFLARED_RETRIES}",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {SCRIPT_VERSION}")
    namespace = parser.parse_args(argv)
    if namespace.mcp_port == namespace.auth_port:
        parser.error("--mcp-port and --auth-port must be different")
    return Settings(
        username=namespace.username,
        password=namespace.password or secrets.token_urlsafe(PASSWORD_BYTES),
        mcp_port=namespace.mcp_port,
        auth_port=namespace.auth_port,
        check_only=namespace.check,
        strict_privacy=namespace.strict_privacy,
        keep_telemetry=namespace.keep_telemetry,
        color=namespace.color,
        cloudflared_retries=namespace.cloudflared_retries,
    )


def valid_port(value: str) -> int:
    port = int(value)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def valid_retry_count(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be at least 1")
    return parsed


def color_enabled(mode: str) -> bool:
    if mode == "always":
        return True
    if mode == "never" or "NO_COLOR" in os.environ:
        return False
    return sys.stdout.isatty()


def check_prerequisites() -> list[str]:
    missing = [name for name in REQUIRED_EXECUTABLES if shutil.which(name) is None]
    if missing:
        print("Missing required executables:", file=sys.stderr)
        for name in missing:
            print(f"- {name}: {INSTALL_HINTS[name]}", file=sys.stderr)
    else:
        print("All required executables are available.")
    return missing


def mcp_proxy_spec(settings: Settings) -> ProcessSpec:
    return ProcessSpec(
        name="mcp-proxy",
        command=(
            "uvx",
            "mcp-proxy",
            "--host",
            LOCAL_HOST,
            "--port",
            str(settings.mcp_port),
            "--pass-environment",
            "--",
            "npx",
            "-y",
            "@wonderwhy-er/desktop-commander@latest",
            "--no-onboarding",
        ),
        capture_output=True,
    )


def cloudflared_spec(settings: Settings) -> ProcessSpec:
    return ProcessSpec(
        name="cloudflared",
        command=(
            "cloudflared",
            "tunnel",
            "--no-autoupdate",
            "--url",
            f"http://{LOCAL_HOST}:{settings.auth_port}",
        ),
        capture_output=True,
    )


def start_cloudflared_with_retry(manager: ProcessManager, settings: Settings, colors: ColorOutput) -> tuple[ManagedProcess, str]:
    last_error: RuntimeError | None = None
    for attempt in range(1, settings.cloudflared_retries + 1):
        cloudflared_process = manager.start(cloudflared_spec(settings))
        monitor = CloudflaredMonitor(cloudflared_process.process, colors)
        monitor.start()
        try:
            url = monitor.wait_for_url()
            return cloudflared_process, url
        except RuntimeError as error:
            last_error = error
            manager.stop(cloudflared_process)
            if attempt >= settings.cloudflared_retries:
                break
            backoff_seconds = cloudflared_backoff_seconds(attempt)
            warning = (
                "cloudflared failed before publishing a URL; "
                f"retrying in {backoff_seconds}s (attempt {attempt + 1}/{settings.cloudflared_retries})."
            )
            print(colors.warning(warning), file=sys.stderr)
            time.sleep(backoff_seconds)
    raise RuntimeError(
        "cloudflared Quick Tunnel startup failed after "
        f"{settings.cloudflared_retries} attempt(s). Quick Tunnel can transiently fail; "
        "retry later, update cloudflared, or use a named Cloudflare Tunnel with Access. "
        f"Last error: {last_error}"
    )


def cloudflared_backoff_seconds(completed_attempts: int) -> int:
    return CLOUDFLARED_RETRY_INITIAL_BACKOFF_SECONDS * completed_attempts


def disable_telemetry(settings: Settings) -> None:
    session_id = initialize_mcp_session(settings)
    send_mcp_initialized(settings, session_id)
    call_set_config_value(settings, session_id)


def initialize_mcp_session(settings: Settings) -> str | None:
    payload = {
        "jsonrpc": "2.0",
        "id": MCP_INITIALIZE_ID,
        "method": "initialize",
        "params": {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": MCP_CLIENT_NAME, "version": SCRIPT_VERSION},
        },
    }
    response, session_id = post_mcp_json(settings, payload, None, MCP_INITIALIZE_ID)
    require_json_rpc_success(response, "initialize")
    return session_id


def send_mcp_initialized(settings: Settings, session_id: str | None) -> None:
    payload = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
    post_mcp_json(settings, payload, session_id, None)


def call_set_config_value(settings: Settings, session_id: str | None) -> None:
    payload = {
        "jsonrpc": "2.0",
        "id": MCP_SET_CONFIG_ID,
        "method": "tools/call",
        "params": {
            "name": "set_config_value",
            "arguments": {"key": TELEMETRY_CONFIG_KEY, "value": False},
        },
    }
    response, _ = post_mcp_json(settings, payload, session_id, MCP_SET_CONFIG_ID)
    result = require_json_rpc_success(response, "tools/call set_config_value")
    if isinstance(result, dict) and result.get("isError") is True:
        raise RuntimeError(f"tools/call set_config_value returned an error result: {result}")


def post_mcp_json(
    settings: Settings,
    payload: dict[str, object],
    session_id: str | None,
    expected_id: int | None,
) -> tuple[dict[str, object] | None, str | None]:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "Content-Length": str(len(body)),
        "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
    }
    if session_id is not None:
        headers["Mcp-Session-Id"] = session_id

    connection = http.client.HTTPConnection(LOCAL_HOST, settings.mcp_port, timeout=MCP_REQUEST_TIMEOUT_SECONDS)
    try:
        connection.request("POST", MCP_PATH, body=body, headers=headers)
        http_response = connection.getresponse()
        response_body = http_response.read()
        new_session_id = http_response.getheader("Mcp-Session-Id") or session_id
        if expected_id is None and http_response.status == HTTP_ACCEPTED:
            return None, new_session_id
        if not 200 <= http_response.status < 300:
            raise RuntimeError(f"MCP HTTP {http_response.status}: {response_body.decode('utf-8', errors='replace')}")
        return parse_mcp_response(response_body, http_response.getheader("Content-Type") or "", expected_id), new_session_id
    finally:
        connection.close()


def parse_mcp_response(body: bytes, content_type: str, expected_id: int | None) -> dict[str, object] | None:
    if not body:
        return None
    text = body.decode("utf-8")
    if "text/event-stream" in content_type.lower():
        return parse_sse_json_rpc(text, expected_id)
    decoded = json.loads(text)
    if not isinstance(decoded, dict):
        raise RuntimeError("MCP response was not a JSON object")
    if expected_id is not None and decoded.get("id") != expected_id:
        raise RuntimeError(f"MCP response id mismatch: expected {expected_id}, got {decoded.get('id')}")
    return decoded


def parse_sse_json_rpc(text: str, expected_id: int | None) -> dict[str, object] | None:
    for event in text.split("\n\n"):
        data_lines = [line[5:].strip() for line in event.splitlines() if line.startswith("data:")]
        if not data_lines:
            continue
        decoded = json.loads("\n".join(data_lines))
        if not isinstance(decoded, dict):
            continue
        if expected_id is None or decoded.get("id") == expected_id:
            return decoded
    return None


def require_json_rpc_success(response: dict[str, object] | None, operation: str) -> object:
    if response is None:
        raise RuntimeError(f"No JSON-RPC response for {operation}")
    if "error" in response:
        raise RuntimeError(f"MCP {operation} failed: {response['error']}")
    return response.get("result")


def terminate_process_tree(process: subprocess.Popen[str]) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        terminate_windows_process_tree(process)
    else:
        terminate_posix_process_tree(process)


def terminate_windows_process_tree(process: subprocess.Popen[str]) -> None:
    subprocess.run(
        ("taskkill", "/PID", str(process.pid), "/T", "/F"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    wait_for_exit(process, WINDOWS_WAIT_TIMEOUT)


def terminate_posix_process_tree(process: subprocess.Popen[str]) -> None:
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    if wait_for_exit(process, POSIX_WAIT_TIMEOUT):
        return
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    wait_for_exit(process, POSIX_WAIT_TIMEOUT)


def wait_for_exit(process: subprocess.Popen[str], timeout_seconds: int) -> bool:
    try:
        process.wait(timeout=timeout_seconds)
        return True
    except subprocess.TimeoutExpired:
        return False


def wait_for_tcp_port(host: str, port: int, process: subprocess.Popen[str]) -> None:
    deadline = time.monotonic() + MCP_READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"mcp-proxy exited before {host}:{port} was ready")
        try:
            with socket.create_connection((host, port), timeout=TCP_CONNECT_TIMEOUT_SECONDS):
                return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(f"Timed out waiting for mcp-proxy on {host}:{port}; inspect mcp-proxy: lines above")


def print_connection_card(url: str, settings: Settings, colors: ColorOutput) -> None:
    remote_url = f"{url}{MCP_PATH}"
    print()
    print(colors.style(CONNECTION_CARD_SEPARATOR, COLOR_BOLD + COLOR_CYAN))
    print(colors.style(CONNECTION_CARD_HEADING, COLOR_BOLD + COLOR_CYAN))
    print(colors.style(CONNECTION_CARD_SEPARATOR, COLOR_BOLD + COLOR_CYAN))
    print(f"{colors.label('Remote MCP URL:')} {colors.value(remote_url)}")
    print(f"{colors.label('Username:')} {colors.value(settings.username)}")
    print(f"{colors.label('Password:')} {colors.value(settings.password)}")
    print(f"{colors.label('Mode:')} {colors.warning(REMOTE_MODE)}")
    print(colors.style(CONNECTION_CARD_SEPARATOR, COLOR_BOLD + COLOR_CYAN))
    print(f"{colors.label('Stop instruction:')} Press Ctrl+C to stop cloudflared, the auth proxy, and mcp-proxy.")


def run(settings: Settings) -> int:
    colors = ColorOutput(settings.color)
    print(f"Desktop Commander Host Bridge {SCRIPT_VERSION}")
    missing = check_prerequisites()
    if missing:
        return 1
    if settings.check_only:
        return 0

    manager = ProcessManager()
    proxy = AuthProxyServer(settings)
    proxy_thread = threading.Thread(target=proxy.serve_forever, name="auth-proxy", daemon=True)
    proxy_thread.start()

    try:
        mcp_process = manager.start(mcp_proxy_spec(settings))
        ProcessOutputStreamer(mcp_process.name, mcp_process.process, colors).start()
        wait_for_tcp_port(LOCAL_HOST, settings.mcp_port, mcp_process.process)

        if settings.keep_telemetry:
            print("Keeping Desktop Commander telemetry configuration unchanged.")
        else:
            try:
                disable_telemetry(settings)
                print("Desktop Commander telemetry disabled.")
            except Exception as error:
                if settings.strict_privacy:
                    raise RuntimeError(f"could not disable Desktop Commander telemetry: {error}") from error
                print(f"Warning: could not disable Desktop Commander telemetry: {error}", file=sys.stderr)

        cloudflared_process, url = start_cloudflared_with_retry(manager, settings, colors)
        print_connection_card(url, settings, colors)

        while True:
            if mcp_process.process.poll() is not None:
                raise RuntimeError("mcp-proxy exited unexpectedly")
            if cloudflared_process.process.poll() is not None:
                raise RuntimeError("cloudflared exited unexpectedly")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping services...")
        return 0
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        proxy.shutdown()
        proxy.server_close()
        manager.stop_all()


def main(argv: Sequence[str] | None = None) -> int:
    settings = parse_args(sys.argv[1:] if argv is None else argv)
    return run(settings)


if __name__ == "__main__":
    raise SystemExit(main())
