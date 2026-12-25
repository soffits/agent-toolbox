from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import pathlib
import sys
import urllib.parse

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))


def load_reddit_read():
    loader = importlib.machinery.SourceFileLoader("reddit_read", str(SCRIPTS / "reddit-read"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


def comment(name, parent, *replies):
    data = {"name": f"t1_{name}", "parent_id": parent if parent.startswith("t") else f"t1_{parent}", "author": "a",
            "body": f"text of {name}", "score": 2, "created_utc": 0, "permalink": f"/comments/post/_/{name}/",
            "replies": {"data": {"children": list(replies)}} if replies else ""}
    return {"kind": "t1", "data": data}


def more(parent, *ids):
    return {"kind": "more", "data": {"parent_id": parent, "children": list(ids)}}


def listing(comments, header=0):
    post = {"title": "T", "author": "op", "num_comments": header, "created_utc": 0, "permalink": "/r/x/comments/post/t/"}
    return [{"data": {"children": [{"kind": "t3", "data": post}]}}, {"data": {"children": comments}}]


def legacy(name, parent):
    markup = (f'<div class=" thing id-t1_{name} comment " data-author="b" data-permalink="/comments/post/_/{name}/">'
              '<p class="tagline"><span class="score likes" title="4"></span><span class="score unvoted" title="3">'
              '</span><time datetime="1970-01-02T03:04:05+00:00"></time></p></div>')
    return {"kind": "t1", "data": {"id": f"t1_{name}", "parent": parent, "content": markup, "contentText": "a < b"}}


def legacy_more(parent, *ids):
    markup = (f'<div class=" thing morechildren "><a onclick="return morechildren(this, \'t3_post\', \'new\', '
              f'\'{",".join(ids)}\', \'False\')">load more comments</a></div>')
    return {"kind": "more", "data": {"id": f"t1_{ids[0]}", "parent": parent, "content": markup}}


class Site:
    def __init__(self, thread, branches, batches):
        self.thread, self.branches, self.batches = thread, branches, list(batches)
        self.asked = []

    def __call__(self, page, path):
        url = urllib.parse.urlsplit(path)
        if url.path == "/api/morechildren":
            self.asked.append(urllib.parse.parse_qs(url.query)["children"][0].split(","))
            return {"json": {"errors": [], "data": {"things": self.batches.pop(0)}}}
        if "/_/" in url.path:
            node = url.path.rsplit("/", 1)[1].removesuffix(".json")
            self.asked.append(node)
            return listing(self.branches.get(node, []))
        return self.thread


def deep_site():
    return Site(
        listing([comment("a", "t3_post", comment("b", "a", more("t1_b"))), comment("z", "t3_post"),
                 more("t3_post", "m", "n", "gone")], header=9),
        {"b": [comment("b", "a", comment("c", "b", comment("d", "c", more("t1_d"))))],
         "d": [comment("d", "c", comment("e", "d"))]},
        [[legacy("m", "t3_post"), legacy_more("t3_post", "n", "gone")],
         [legacy("n", "t3_post"), legacy_more("t3_post", "gone")], [legacy_more("t3_post", "gone")]],
    )


def test_every_reply_is_read_whatever_its_depth(monkeypatch, capsys):
    reddit = load_reddit_read()
    site = deep_site()
    monkeypatch.setattr(reddit, "_api", site)
    data = reddit.read_thread(None, "post")
    assert [(c["id"], c["depth"]) for c in data["comments"]] == [
        ("t1_a", 0), ("t1_b", 1), ("t1_c", 2), ("t1_d", 3), ("t1_e", 4), ("t1_z", 0), ("t1_m", 0), ("t1_n", 0)]
    assert site.asked == ["b", "d", ["m", "n", "gone"], ["n", "gone"], ["gone"], "gone"]
    loaded = data["comments"][6]
    assert (loaded["author"], loaded["score"], loaded["created"], loaded["body"]) == (
        "b", 3, "1970-01-02T03:04", "a < b")
    assert data["missing"] == 1
    reddit.print_thread(data, 0)
    assert "8 comments loaded, 1 fewer than the 9 the post counts" in capsys.readouterr().out


def test_a_limit_leaves_the_other_top_level_threads_unread(monkeypatch):
    reddit = load_reddit_read()
    site = deep_site()
    monkeypatch.setattr(reddit, "_api", site)
    data = reddit.read_thread(None, "post", limit=1)
    assert [c["id"] for c in data["comments"]] == ["t1_a", "t1_b", "t1_c", "t1_d", "t1_e"]
    assert site.asked == ["b", "d"]
    assert (data["limited"], data["missing"]) == (1, 0)


def test_a_comment_link_reads_that_branch(monkeypatch):
    reddit = load_reddit_read()
    monkeypatch.setattr(reddit, "_api", deep_site())
    data = reddit.read_thread(None, "post", "b")
    assert [(c["id"], c["depth"]) for c in data["comments"]] == [("t1_b", 0), ("t1_c", 1), ("t1_d", 2), ("t1_e", 3)]
    assert data["missing"] == 0 and data["url"].endswith("/comments/post/t/b/")


@pytest.mark.parametrize("statuses, fails", [([429, 200], False), ([500, 500, 500], True), ([403], True)])
def test_a_refused_request_is_retried_then_fails_the_read(monkeypatch, statuses, fails):
    reddit = load_reddit_read()
    left, waited = list(statuses), []
    monkeypatch.setattr(reddit.time, "sleep", waited.append)
    monkeypatch.setattr(reddit, "eval_js", lambda page, js: json.dumps(
        {"status": left.pop(0), "left": "50", "reset": "30", "data": {"ok": 1}}))
    if fails:
        with pytest.raises(reddit.RedditError):
            reddit._api(None, "/comments/post.json")
    else:
        assert reddit._api(None, "/comments/post.json") == {"ok": 1}
        assert waited == [31]
    assert not left


def test_a_spent_quota_is_waited_out_before_the_next_request_only(monkeypatch):
    reddit = load_reddit_read()
    waited = []
    monkeypatch.setattr(reddit.time, "sleep", waited.append)
    monkeypatch.setattr(reddit, "eval_js", lambda page, js: json.dumps(
        {"status": 200, "left": "0", "reset": "30", "data": {}}))
    reddit._api(None, "/comments/post.json")
    assert waited == []
    reddit._api(None, "/comments/post.json")
    assert waited == [30]


@pytest.mark.parametrize("url, ids", [
    ("https://www.reddit.com/r/x/comments/abc/a_title/", ("abc", None)),
    ("https://www.reddit.com/r/x/comments/abc/comment/def/?context=3", ("abc", "def")),
    ("https://old.reddit.com/r/x/comments/abc/a_title/def/", ("abc", "def")),
    ("https://www.reddit.com/comments/abc", ("abc", None)),
])
def test_thread_links(url, ids):
    assert load_reddit_read()._thread_ids(url).groups() == ids
