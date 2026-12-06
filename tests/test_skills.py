from __future__ import annotations

import pathlib
import re

import pytest
import yaml

SKILLS = pathlib.Path(__file__).resolve().parents[1] / "skills"
NAMES = sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))
NAME_RULE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def frontmatter(name: str) -> dict:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert match, f"{name}: no frontmatter"
    return yaml.safe_load(match.group(1))


@pytest.mark.parametrize("name", NAMES)
def test_frontmatter_follows_the_spec(name):
    meta = frontmatter(name)
    assert meta["name"] == name and len(name) <= 64 and NAME_RULE.match(name)
    assert 0 < len(meta["description"]) <= 1024
    assert set(meta) <= FIELDS
    assert meta["license"] == "AGPL-3.0-or-later"
    assert 0 < len(meta["compatibility"]) <= 500


def test_every_skill_folder_has_a_skill_file():
    assert NAMES == sorted(p.name for p in SKILLS.iterdir() if p.is_dir())


SUPPORT_DIRS = ("references", "templates", "scripts", "assets", "examples")
LINKED = re.compile(r"(?:\]\(|`|(?:^|[\s\"']))((?:" + "|".join(SUPPORT_DIRS) + r")/[^\s)`\"'<>]+)", re.M)
CROSS_SKILL = re.compile(r"(?<![\w/.-])([a-z0-9-]+)/((?:" + "|".join(SUPPORT_DIRS) + r")/[^\s)`\"'<>]+)")


def named_paths(pattern: re.Pattern, text: str) -> list[tuple[str, ...]]:
    found = []
    for match in pattern.finditer(text):
        groups = tuple(g.rstrip(".,;:") for g in match.groups())
        if not re.search(r"[*?\[\]<>]", groups[-1]) and re.search(r"[A-Za-z0-9]$", groups[-1]):
            found.append(groups)
    return found


def shipped_files(skill: pathlib.Path) -> set[str]:
    return {
        str(p.relative_to(skill))
        for folder in SUPPORT_DIRS
        for p in (skill / folder).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }


@pytest.mark.parametrize("name", NAMES)
def test_skill_files_and_skill_md_links_match(name):
    skill = SKILLS / name
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    linked = {path for (path,) in named_paths(LINKED, text)}
    shipped = shipped_files(skill)
    assert not shipped - linked, f"{name}: shipped but not named in SKILL.md, so installers that copy only linked files drop them: {sorted(shipped - linked)}"
    assert not linked - shipped, f"{name}: SKILL.md names files the skill does not ship: {sorted(linked - shipped)}"


@pytest.mark.parametrize("name", NAMES)
def test_pointers_into_other_skills_resolve(name):
    for path in SKILLS.joinpath(name).rglob("*.md"):
        for other, rel in named_paths(CROSS_SKILL, path.read_text(encoding="utf-8")):
            if other in NAMES:
                assert (SKILLS / other / rel).is_file(), f"{path.relative_to(SKILLS)}: {other}/{rel}"


def test_readme_lists_every_skill():
    readme = (SKILLS.parent / "README.md").read_text(encoding="utf-8")
    table = set(re.findall(r"`([a-z0-9-]+)`", "\n".join(line for line in readme.splitlines() if line.startswith("| `"))))
    assert table == set(NAMES)


def test_no_absolute_home_paths():
    home = re.compile(r"(?<![\w.])/(home|Users)/[A-Za-z]")
    for path in SKILLS.rglob("*"):
        if path.is_file() and path.suffix not in {".png", ".jpg", ".pyc"}:
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert not home.search(text), path
