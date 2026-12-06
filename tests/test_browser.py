from __future__ import annotations

import http.server
import pathlib
import shutil
import subprocess
import sys
import threading
import time

import pytest

HERE = pathlib.Path(__file__).parent
SCRIPTS = HERE.parents[0] / "skills" / "desktop-browser" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import browser  # noqa: E402


class FakeCDP(http.server.BaseHTTPRequestHandler):
    closed: list[str] = []

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/json/close/"):
            FakeCDP.closed.append(self.path.rsplit("/", 1)[1])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args):
        pass


@pytest.fixture
def cdp():
    FakeCDP.closed = []
    server = http.server.HTTPServer(("127.0.0.1", 0), FakeCDP)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()


class Setup:

    def __init__(self, tmp_path: pathlib.Path, cfg: dict):
        self.cfg = cfg
        self.opened = tmp_path / "state" / "opened-tabs"

    def browser(self, session):
        return browser.Browser(self.cfg, session)


def make_setup(tmp_path: pathlib.Path, port: int, **extra) -> Setup:
    profile = tmp_path / "chromium"
    profile.mkdir()
    (profile / "DevToolsActivePort").write_text(f"{port}\n/devtools/browser/x\n")
    log = tmp_path / "ab.log"
    fake_ab = tmp_path / "agent-browser"
    fake_ab.write_text(f"#!/bin/sh\necho \"$@\" >> {log}\n")
    fake_ab.chmod(0o755)
    cfg = {"agent_browser": [str(fake_ab)], "profile_dir": str(profile), "launcher": ["true"],
           "agent_profile": "Profile 1", "state_dir": str(tmp_path / "state"), **extra}
    return Setup(tmp_path, cfg)


def test_done_closes_only_the_calling_sessions_tabs(tmp_path, cdp):
    setup = make_setup(tmp_path, cdp)
    now = int(time.time())
    opened = setup.opened
    opened.parent.mkdir(parents=True)
    opened.write_text(f"AAA {now} s1\nBBB {now} s2\nCCC {now} s1\nDDD {now}\n")
    assert setup.browser("s1").run(["done"]) == 0
    assert sorted(FakeCDP.closed) == ["AAA", "CCC"]
    assert opened.read_text().split() == ["BBB", str(now), "s2", "DDD", str(now)]


def test_done_without_a_session_leaves_other_sessions_tabs(tmp_path, cdp):
    setup = make_setup(tmp_path, cdp)
    now = int(time.time())
    opened = setup.opened
    opened.parent.mkdir(parents=True)
    opened.write_text(f"AAA {now} s1\nDDD {now}\n")
    setup.browser(None).run(["done"])
    assert FakeCDP.closed == ["DDD"]


def test_new_sweeps_stale_tabs_and_records_the_new_one(tmp_path, cdp, monkeypatch):
    setup = make_setup(tmp_path, cdp)
    old = int(time.time()) - browser.MAX_AGE - 10
    opened = setup.opened
    opened.parent.mkdir(parents=True)
    opened.write_text(f"OLD {old} s2\nFRESH {int(time.time())} s2\n")
    b = setup.browser("s1")
    fake_helper = tmp_path / "helper.sh"
    fake_helper.write_text("#!/bin/sh\necho \"$@\" > \"$(dirname \"$0\")/helper.args\"\necho NEWTAB\n")
    fake_helper.chmod(0o755)
    b.helper = [str(fake_helper)]
    assert b.run(["new", "https://example.org/"]) == 0
    assert FakeCDP.closed == ["OLD"]
    assert (tmp_path / "helper.args").read_text().split() == ["new", "Profile", "1", "https://example.org/"]
    lines = opened.read_text().splitlines()
    assert lines[0].startswith("FRESH ") and lines[1].startswith("NEWTAB ") and lines[1].endswith(" s1")
    assert f"--cdp {cdp} tab NEWTAB" in (tmp_path / "ab.log").read_text()


def test_control_check_blocks_actions_but_not_reads(tmp_path, cdp):
    setup = make_setup(tmp_path, cdp, control_check=["sh", "-c", "exit 3"])
    b = setup.browser("s1")
    with pytest.raises(SystemExit) as stop:
        b.run(["click", "@e3"])
    assert stop.value.code == 3
    assert b.run(["snapshot"]) == 0
    assert f"--cdp {cdp} snapshot" in (tmp_path / "ab.log").read_text()


def test_cookies_clear_is_refused_before_reaching_the_browser(tmp_path, cdp, capsys):
    setup = make_setup(tmp_path, cdp)
    assert setup.browser("s1").run(["cookies", "clear"]) == 2
    assert "Network.deleteCookies" in capsys.readouterr().err
    assert not (tmp_path / "ab.log").exists()
    assert setup.browser("s1").run(["cookies", "get"]) == 0


def test_fill_secret_keeps_the_value_off_argv(tmp_path, cdp, capsys):
    setup = make_setup(tmp_path, cdp, secret=["sh", "-c", "echo hunter2-{field}", "x", "{item}"])
    assert setup.browser("s1").run(["fill-secret", "#pw", "Some item"]) == 0
    log = (tmp_path / "ab.log").read_text()
    assert "hunter2" not in log and "batch --bail --json" in log
    assert "filled, length" in capsys.readouterr().out


def test_session_comes_from_the_flag_then_the_configured_variable(tmp_path, cdp, monkeypatch):
    setup = make_setup(tmp_path, cdp, session_env="MY_SESSION")
    config = tmp_path / "toolbox.toml"
    config.write_text(f'[browser]\nagent_browser = ["{setup.cfg["agent_browser"][0]}"]\nprofile_dir = "{setup.cfg["profile_dir"]}"\n'
                      f'launcher = ["true"]\nstate_dir = "{tmp_path / "state"}"\nsession_env = "MY_SESSION"\n')
    monkeypatch.setenv("AGENT_TOOLBOX_CONFIG", str(config))
    monkeypatch.delenv("BROWSER_SESSION", raising=False)
    now = int(time.time())
    setup.opened.parent.mkdir(parents=True)
    setup.opened.write_text(f"AAA {now} s1\nBBB {now} s2\nCCC {now} s3\n")
    monkeypatch.setenv("MY_SESSION", "s1")
    assert browser.main(["done"]) == 0
    assert browser.main(["--session", "s2", "done"]) == 0
    assert sorted(FakeCDP.closed) == ["AAA", "BBB"]
    assert setup.opened.read_text().split() == ["CCC", str(now), "s3"]


def test_missing_launcher_is_a_plain_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("AGENT_TOOLBOX_CONFIG", str(tmp_path / "none.toml"))
    monkeypatch.setenv("HOME", str(tmp_path))
    assert browser.main(["new", "https://example.org/"]) == 1
    assert "launcher" in capsys.readouterr().err


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("name", ["chromium_profile_cache.test.mjs", "chromium_cookie_domains.test.mjs"])
def test_node_tests(name):
    r = subprocess.run(["node", "--test", str(HERE / name)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
