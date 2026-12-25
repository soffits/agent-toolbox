from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

import pytest

from test_reddit_read import load_reddit_read

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

CHROMIUM = os.environ.get("CHROMIUM_BIN") or next(
    filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))), None)
pytestmark = pytest.mark.skipif(not CHROMIUM or not shutil.which("node"), reason="needs chromium and node")

LAZY_PAGE = """<!doctype html><title>{title}</title><body><div id=list></div><div id=end>end</div><script>
let n = 0
const add = () => {{ for (let i = 0; i < 10; i++) {{
  const d = document.createElement('p'); d.style.height = '200px'; d.textContent = '{title} ' + n++; list.append(d) }} }}
add()
new IntersectionObserver(seen => {{ if (seen[0].isIntersecting && n < 40) add() }}, {{ rootMargin: '600px' }}).observe(end)
</script>"""

LAUNCHER = """import sys, time, urllib.parse, urllib.request
url = sys.argv[-1]
if url != "about:blank" and url.split(":")[0] not in ("http", "https", "data", "file"):
    url = "chrome://newtab/"
opened = "http://127.0.0.1:{port}/json/new?" + urllib.parse.quote(url, safe="")
urllib.request.urlopen(urllib.request.Request(opened, method="PUT"))
time.sleep(1)
"""


@pytest.fixture
def chromium(request, tmp_path, monkeypatch):
    profile = tmp_path / "chromium"
    flags = []
    if delay := getattr(request, "param", 0):
        prefix = tmp_path / "slow-renderer"
        prefix.write_text(f'#!/bin/sh\nsleep {delay}\nexec "$@"\n')
        prefix.chmod(0o700)
        flags.append(f"--renderer-cmd-prefix={prefix}")
    proc = subprocess.Popen([CHROMIUM, "--headless=new", "--no-sandbox", "--remote-debugging-port=0", "--no-first-run",
                             *flags, f"--user-data-dir={profile}", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    port_file = profile / "DevToolsActivePort"
    deadline = time.time() + 20
    while not (port_file.exists() and port_file.read_text().strip()):
        if proc.poll() is not None or time.time() > deadline:
            proc.kill()
            pytest.skip(f"{CHROMIUM} did not start headless; point CHROMIUM_BIN at a working one")
        time.sleep(0.1)
    port = port_file.read_text().split()[0]
    launcher = tmp_path / "launcher.py"
    launcher.write_text(LAUNCHER.format(port=port))
    launch = [sys.executable, str(launcher)]
    config = tmp_path / "toolbox.toml"
    config.write_text(f"[browser]\nlauncher = {json.dumps(launch)}\nagent_browser = [\"true\"]\n"
                      f"profile_dir = {json.dumps(str(profile))}\nstate_dir = {json.dumps(str(tmp_path / 'state'))}\n")
    monkeypatch.setenv("AGENT_TOOLBOX_CONFIG", str(config))
    monkeypatch.setenv("CHROMIUM_PROFILE_DIR", str(profile))
    monkeypatch.setenv("BROWSER_LAUNCHER", json.dumps(launch))

    def pages():
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list") as r:
            return {t["id"]: t["url"] for t in json.load(r) if t["type"] == "page"}

    yield pages
    proc.terminate()
    proc.wait(timeout=20)


def test_tabs_opened_at_the_same_moment_go_to_their_own_callers(chromium, tmp_path):
    page = tmp_path / "a page.html"
    page.write_text("<title>file</title>")
    asked = [f"data:text/html,<title>caller-{i}</title>" for i in range(3)] + [str(page)]
    urls = asked[:-1] + [page.as_uri()]
    opens = [subprocess.Popen(["node", str(SCRIPTS / "chromium_profiles.mjs"), "new", "Default", url],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for url in asked]
    got = [(p.communicate(timeout=60), p.returncode) for p in opens]
    assert [code for _, code in got] == [0] * len(urls), got
    live = chromium()
    assert [live[out.strip()] for (out, _), _ in got] == urls
    assert len(live) == len(urls) + 1


@pytest.mark.parametrize("chromium", [3], indirect=True)
def test_a_new_tab_is_on_its_page_when_the_command_returns(chromium, tmp_path):
    page = tmp_path / "page.html"
    page.write_text("<title>file</title>")
    opened = subprocess.run(["node", str(SCRIPTS / "chromium_profiles.mjs"), "new", "Default", str(page)],
                            capture_output=True, text=True, timeout=60)
    assert opened.returncode == 0, opened.stderr
    assert chromium()[opened.stdout.strip()] == page.as_uri()


def test_concurrent_reads_each_see_and_scroll_only_their_own_page(chromium, tmp_path):
    reddit = load_reddit_read()
    extract = ("JSON.stringify({title: document.title, items: [...document.querySelectorAll('p')]"
               ".map(p => ({permalink: p.textContent}))})")
    results = {}

    def read(name):
        page = tmp_path / f"{name}.html"
        page.write_text(LAZY_PAGE.format(title=name))
        results[name] = reddit._crawl(page.as_uri(), "document.querySelector('p')", extract, "items", want=30)

    readers = [threading.Thread(target=read, args=(name,)) for name in ("first", "second", "third")]
    for reader in readers:
        reader.start()
    for reader in readers:
        reader.join(timeout=120)
    assert sorted(results) == ["first", "second", "third"]
    for name, data in results.items():
        assert data["title"] == name
        assert len(data["items"]) >= 30
        assert all(item["permalink"].startswith(f"{name} ") for item in data["items"])
    assert list(chromium().values()) == ["about:blank"]
