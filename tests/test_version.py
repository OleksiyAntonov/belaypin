# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of versioning (FR-VER-001..005)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from belaypin.config import load
from belaypin.version import (
    Project,
    VersionError,
    bumped,
    check_changelog,
    check_release_tag,
    parse,
    release_changelog,
)
from tests.conftest import BASE, CHANGELOG, TRACE, VERSION, Writer

DAY = dt.date(2026, 3, 4)

UV_LOCK = """\
version = 1

[[package]]
name = "demo"
version = "1.2.3"
source = { editable = "." }

[[package]]
name = "other"
version = "1.2.3"
source = { registry = "https://pypi.org/simple" }
"""


def _project(root: Path) -> Project:
    return Project(load(root))


def test_parse_and_bump() -> None:
    assert parse("10.0.7") == (10, 0, 7)
    assert bumped("1.2.3", "major") == "2.0.0"
    assert bumped("1.2.3", "minor") == "1.3.0"
    assert bumped("1.2.3", "patch") == "1.2.4"
    with pytest.raises(VersionError, match=r"not MAJOR\.MINOR\.PATCH"):
        parse("1.2")
    with pytest.raises(VersionError, match="unknown part"):
        bumped("1.2.3", "micro")


def test_release_changelog_moves_unreleased() -> None:
    text = release_changelog(CHANGELOG, "1.3.0", DAY)
    assert (
        "## [Unreleased]\n\n## [1.3.0] - 2026-03-04\n\n### Added\n\n- Waving.\n\n## [1.2.3]" in text
    )
    with pytest.raises(VersionError, match="Unreleased section is empty"):
        release_changelog("## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n", "1.1.0", DAY)
    assert release_changelog("## [Unreleased]\n\n- New.\n", "0.1.0", DAY).endswith(
        "## [0.1.0] - 2026-03-04\n\n- New.\n"
    )


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("## [1.2.3] - 2026-01-01\n", "the first section must be ## [Unreleased]"),
        ("## [Unreleased]\n## [1.2] - 2026-01-01\n", "invalid heading '## [1.2] - 2026-01-01'"),
        ("## [Unreleased]\n## [1.2.3] - 2026-13-01\n", "invalid heading"),
        ("## [Unreleased]\n## [1.2.3]\n", "invalid heading"),
        ("## [Unreleased]\n## [1.2.3] - 2026-01-02\n## [1.2.3] - 2026-01-01\n", "is not below"),
        ("## [Unreleased]\n## [1.2.2] - 2026-01-01\n", "newest section 1.2.2 differs"),
    ],
)
def test_check_changelog_problems(text: str, problem: str) -> None:
    assert any(problem in item for item in check_changelog(text, "1.2.3", "CHANGELOG.md"))


def test_unreleased_only_changelog_is_valid() -> None:
    assert check_changelog("# Changelog\n\n## [Unreleased]\n", "0.1.0", "CHANGELOG.md") == []


def test_pyproject_check_and_bump(project: Writer) -> None:
    root = project(files={"uv.lock": UV_LOCK})
    assert _project(root).check() == []
    assert _project(root).bump("minor", DAY) == "1.3.0"
    assert 'version = "1.3.0"' in (root / "pyproject.toml").read_text()
    lock = (root / "uv.lock").read_text()
    assert 'name = "demo"\nversion = "1.3.0"' in lock
    assert 'name = "other"\nversion = "1.2.3"' in lock
    assert "## [1.3.0] - 2026-03-04" in (root / "CHANGELOG.md").read_text()
    assert _project(root).check() == []


def test_pyproject_version_outside_project_table_is_ignored(project: Writer) -> None:
    pyproject = BASE.replace('version = "1.2.3"\n', "") + '[tool.x]\nversion = "9.9.9"\n' + VERSION
    with pytest.raises(VersionError, match=r"expected exactly one \[project\] version"):
        _project(project(pyproject)).read()


def test_stale_uv_lock(project: Writer) -> None:
    root = project(
        files={"uv.lock": UV_LOCK.replace('"1.2.3"\nsource = { e', '"1.0.0"\nsource = { e')}
    )
    assert _project(root).check() == ["uv.lock: demo differs from 1.2.3; run `uv lock`"]


def test_bump_refuses_inconsistent_state(project: Writer) -> None:
    root = project(files={"CHANGELOG.md": "## [Unreleased]\n\n- x\n\n## [1.0.0] - 2026-01-01\n"})
    with pytest.raises(VersionError, match="fix before bumping"):
        _project(root).bump("patch", DAY)
    with pytest.raises(VersionError, match="unknown part"):
        _project(root).bump("micro", DAY)


def test_missing_changelog_and_invalid_version(project: Writer) -> None:
    root = project(BASE.replace('"1.2.3"', '"1.2"') + VERSION)
    (root / "CHANGELOG.md").unlink()
    assert _project(root).check() == [
        "pyproject.toml: '1.2' is not MAJOR.MINOR.PATCH",
        "CHANGELOG.md: missing",
    ]


def test_unreadable_primary_source(project: Writer) -> None:
    root = project(BASE.replace('version = "1.2.3"\n', "") + VERSION)
    assert _project(root).check() == [
        "pyproject.toml: expected exactly one [project] version in pyproject.toml, found 0"
    ]


def test_missing_version_configuration(project: Writer) -> None:
    with pytest.raises(VersionError, match="not configured"):
        _project(project(BASE + TRACE))


MULTI = (
    BASE
    + VERSION
    + """
[[tool.belaypin.version.sources]]
type = "json"
file = "custom_components/demo/manifest.json"

[[tool.belaypin.version.sources]]
type = "regex"
file = "src/demo/__init__.py"
pattern = '^__version__ = "([^"]*)"$'

[[tool.belaypin.version.sources]]
type = "json"
file = "store.json"
key = "meta.release"
"""
)

MANIFEST = '{\n  "domain": "demo",\n  "version": "1.2.3"\n}\n'
INIT = '"""Demo."""\n\n__version__ = "1.2.3"\n'
STORE = '{"meta": {"release": "1.2.3"}}\n'


def _multi(project: Writer) -> Path:
    files = {
        "custom_components/demo/manifest.json": MANIFEST,
        "src/demo/__init__.py": INIT,
        "store.json": STORE,
    }
    return project(MULTI, files)


def test_secondary_sources_are_checked_and_bumped(project: Writer) -> None:
    root = _multi(project)
    assert _project(root).check() == []
    assert _project(root).bump("patch", DAY) == "1.2.4"
    assert (root / "custom_components/demo/manifest.json").read_text() == MANIFEST.replace(
        "1.2.3", "1.2.4"
    )
    assert (root / "src/demo/__init__.py").read_text() == INIT.replace("1.2.3", "1.2.4")
    assert json.loads((root / "store.json").read_text()) == {"meta": {"release": "1.2.4"}}


def test_secondary_source_problems(project: Writer) -> None:
    root = _multi(project)
    (root / "src/demo/__init__.py").write_text(INIT.replace("1.2.3", "1.2.0"))
    (root / "store.json").write_text('{"meta": {"release": 5}}')
    (root / "custom_components/demo/manifest.json").unlink()
    assert _project(root).check() == [
        "custom_components/demo/manifest.json: cannot read (No such file or directory)",
        "src/demo/__init__.py: version 1.2.0 differs from 1.2.3",
        "store.json: meta.release is not a string",
    ]


def test_invalid_json_and_missing_regex_match(project: Writer) -> None:
    root = _multi(project)
    (root / "store.json").write_text("{")
    (root / "src/demo/__init__.py").write_text("VERSION = 1\n")
    problems = _project(root).check()
    assert (
        "src/demo/__init__.py: expected exactly one match in src/demo/__init__.py, found 0"
        in problems
    )
    assert any(item.startswith("store.json: invalid JSON") for item in problems)


PACKAGE_JSON = '{\n  "name": "demo-card",\n  "version": "1.2.3",\n  "private": true\n}\n'
PACKAGE_LOCK = {"name": "demo-card", "version": "1.2.3", "packages": {"": {"version": "1.2.3"}}}
NPM = (
    BASE
    + '\n[tool.belaypin.version]\nname = "demo-card"\n'
    + '\n[[tool.belaypin.version.sources]]\ntype = "package-json"\n'
)


def test_package_json_with_lock(project: Writer) -> None:
    root = project(
        NPM, {"package.json": PACKAGE_JSON, "package-lock.json": json.dumps(PACKAGE_LOCK)}
    )
    project_ = _project(root)
    assert project_.settings.name == "demo-card"
    assert project_.check() == []
    assert project_.bump("major", DAY) == "2.0.0"
    assert '"version": "2.0.0",' in (root / "package.json").read_text()
    lock = json.loads((root / "package-lock.json").read_text())
    assert lock["version"] == lock["packages"][""]["version"] == "2.0.0"


def test_package_lock_problems(project: Writer) -> None:
    root = project(NPM, {"package.json": PACKAGE_JSON})
    assert _project(root).check() == ["package-lock.json: missing; run `npm install`"]
    stale = PACKAGE_LOCK | {"version": "1.0.0"}
    (root / "package-lock.json").write_text(json.dumps(stale))
    assert _project(root).check() == [
        "package-lock.json: version differs from 1.2.3; run `npm install`"
    ]


@pytest.mark.parametrize(
    ("tag", "tags", "problem"),
    [
        ("v1.2.3", ["v1.2.3", "v1.2.2"], None),
        ("v1.2.3", ["v1.2.3", "keep", "1.9"], None),
        ("v1.2.2", ["v1.2.2"], "does not match version v1.2.3"),
        ("v1.2.3", ["v1.2.2"], "does not exist"),
        ("v1.2.3", ["v1.2.3", "v2"], "'v2' is not vMAJOR.MINOR.PATCH"),
        ("v1.2.3", ["v1.2.3", "v1.10.0"], "is not the latest release tag v1.10.0"),
    ],
)
def test_check_release_tag(tag: str, tags: list[str], problem: str | None) -> None:
    problems = check_release_tag(tag, tags, "1.2.3")
    if problem is None:
        assert problems == []
    else:
        assert len(problems) == 1
        assert problem in problems[0]
