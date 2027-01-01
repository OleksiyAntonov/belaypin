# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Show, check, bump and pin the project version (FR-VER-001..006).

The project has a Semantic Version ``MAJOR.MINOR.PATCH``. The first
configured source is authoritative; every other source must equal it. A bump
turns the *Unreleased* changelog section into a dated version section and
updates every source in place. Dependency pins must equal the installed
version of their package; ``pin`` updates them. Nothing is committed or tagged.
"""

from __future__ import annotations

import datetime as dt
from importlib import metadata
import json
from pathlib import Path
import re
from typing import Any

from belaypin import vendor
from belaypin.config import Config, Pin, VersionConfig, VersionSource

PARTS = ("major", "minor", "patch")
UNRELEASED = "## [Unreleased]"

_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_HEADING_RE = re.compile(r"^## \[(?P<version>[^\]]+)\](?: - (?P<date>\S+))?\s*$", re.MULTILINE)
_UNRELEASED_RE = re.compile(r"^## \[Unreleased\]\s*$", re.MULTILINE)
_PROJECT_VERSION_RE = re.compile(
    r'(?m)^\[project\][ \t]*\n(?:(?!\[)[^\n]*\n)*?(version\s*=\s*")([^"]*)(")'
)
_PACKAGE_VERSION_RE = re.compile(r'^(  "version": ")([^"]*)(",?)$', re.MULTILINE)


class VersionError(Exception):
    """Inconsistent or invalid version data."""


def parse(version: str) -> tuple[int, int, int]:
    """Return the numeric parts of a ``MAJOR.MINOR.PATCH`` version."""
    match = _VERSION_RE.match(version)
    if match is None:
        raise VersionError(f"{version!r} is not MAJOR.MINOR.PATCH")
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def bumped(version: str, part: str) -> str:
    """Return ``version`` with ``part`` incremented and lower parts reset."""
    major, minor, patch = parse(version)
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    if part == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise VersionError(f"unknown part {part!r}")


def _single(pattern: re.Pattern[str], text: str, what: str) -> re.Match[str]:
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise VersionError(f"expected exactly one {what}, found {len(matches)}")
    return matches[0]


def _replace(match: re.Match[str], group: int, new: str) -> str:
    text = match.string
    return text[: match.start(group)] + new + text[match.end(group) :]


class _File:
    """One versioned file: how to read its version(s) and rewrite them."""

    def __init__(self, root: Path, source: VersionSource, name: str) -> None:
        self.root = root
        self.source = source
        self.path = root / source.file
        self.lock = root / ("uv.lock" if source.kind == "pyproject" else "package-lock.json")
        self.name = name

    def _text(self, path: Path) -> str:
        try:
            return path.read_text("utf-8")
        except OSError as err:
            raise VersionError(
                f"{path.relative_to(self.root).as_posix()}: cannot read ({err.strerror})"
            ) from err

    def _match(self, text: str) -> re.Match[str]:
        kind, where = self.source.kind, self.source.file
        try:
            if kind == "pyproject":
                return _single(_PROJECT_VERSION_RE, text, f"[project] version in {where}")
            if kind == "package-json":
                return _single(_PACKAGE_VERSION_RE, text, f"top-level version in {where}")
            if kind == "json":
                key = re.escape(self.source.key.rsplit(".", 1)[-1])
                return _single(
                    re.compile(rf'("{key}"\s*:\s*")([^"]*)(")'), text, f"{key} in {where}"
                )
            return _single(re.compile(self.source.pattern, re.MULTILINE), text, f"match in {where}")
        except VersionError as err:
            raise VersionError(f"{where}: {err}") from err

    def _group(self) -> int:
        return 1 if self.source.kind == "regex" else 2

    def read(self) -> str:
        """Return the version stored in the source file."""
        text = self._text(self.path)
        if self.source.kind == "json":
            value: Any = _load_json(text, self.source.file)
            for key in self.source.key.split("."):
                value = value.get(key) if isinstance(value, dict) else None
            if not isinstance(value, str):
                raise VersionError(f"{self.source.file}: {self.source.key} is not a string")
        return self._match(text).group(self._group())

    def _lock_pattern(self) -> re.Pattern[str]:
        return re.compile(
            r'(?m)^(\[\[package\]\]\nname = "'
            + re.escape(self.name)
            + r'"\nversion = ")([^"]*)("\nsource = \{ (?:editable|virtual) = "\." \})'
        )

    def lock_problems(self, version: str) -> list[str]:
        """Return mismatches between the source and its lock file, if any."""
        if self.source.kind == "pyproject":
            if not self.lock.is_file():
                return []
            text = self._text(self.lock)
            matches = list(self._lock_pattern().finditer(text))
            if any(match.group(2) != version for match in matches):
                return [f"uv.lock: {self.name} differs from {version}; run `uv lock`"]
        elif self.source.kind == "package-json":
            if not self.lock.is_file():
                return ["package-lock.json: missing; run `npm install`"]
            lock = _load_json(self._text(self.lock), "package-lock.json")
            locked = [lock.get("version"), lock.get("packages", {}).get("", {}).get("version")]
            if any(value != version for value in locked):
                return [f"package-lock.json: version differs from {version}; run `npm install`"]
        return []

    def updates(self, new: str) -> dict[Path, str]:
        """Return the new content of every file touched by a bump."""
        files = {self.path: _replace(self._match(self._text(self.path)), self._group(), new)}
        if self.source.kind == "pyproject" and self.lock.is_file():
            files[self.lock] = self._lock_pattern().sub(rf"\g<1>{new}\g<3>", self._text(self.lock))
        elif self.source.kind == "package-json":
            lock = _load_json(self._text(self.lock), "package-lock.json")
            lock["version"] = new
            lock["packages"][""]["version"] = new
            files[self.lock] = json.dumps(lock, indent=2) + "\n"
        return files


def _load_json(text: str, name: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise VersionError(f"{name}: invalid JSON ({err.msg})") from err


def release_changelog(text: str, version: str, date: dt.date) -> str:
    """Move the *Unreleased* entries into a new dated ``version`` section."""
    match = _single(_UNRELEASED_RE, text, UNRELEASED)
    following = _HEADING_RE.search(text, match.end())
    end = following.start() if following else len(text)
    body = text[match.end() : end].strip("\n")
    if not body.strip():
        raise VersionError("the Unreleased section is empty; nothing to release")
    released = f"{UNRELEASED}\n\n## [{version}] - {date.isoformat()}\n\n{body}\n"
    rest = text[end:]
    return text[: match.start()] + released + ("\n" + rest if rest else "")


def check_changelog(text: str, current: str, name: str) -> list[str]:
    """Return problems in the changelog for the ``current`` version."""
    problems: list[str] = []
    headings = list(_HEADING_RE.finditer(text))
    if not headings or headings[0].group("version") != "Unreleased":
        problems.append(f"{name}: the first section must be {UNRELEASED}")
    released = [h for h in headings if h.group("version") != "Unreleased"]
    previous: tuple[int, int, int] | None = None
    for heading in released:
        version, date = heading.group("version"), heading.group("date")
        try:
            numbers = parse(version)
            dt.date.fromisoformat(date or "")
        except ValueError, VersionError:
            problems.append(f"{name}: invalid heading {heading.group(0).strip()!r}")
            continue
        if previous is not None and numbers >= previous:
            problems.append(f"{name}: {version} is not below the section above it")
        previous = numbers
    if released and released[0].group("version") != current:
        problems.append(
            f"{name}: newest section {released[0].group('version')} differs from version {current}"
        )
    return problems


def installed(package: str) -> str:
    """Return the version of the installed distribution ``package``."""
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError as err:
        raise VersionError(f"{package} is not installed") from err


class _Pin:
    """One dependency pin in a project file."""

    def __init__(self, root: Path, pin: Pin) -> None:
        self.pin = pin
        self.path = root / pin.file

    def _match(self) -> re.Match[str]:
        try:
            text = self.path.read_text("utf-8")
        except OSError as err:
            raise VersionError(f"{self.pin.file}: cannot read ({err.strerror})") from err
        try:
            return _single(re.compile(self.pin.pattern, re.MULTILINE), text, "pin")
        except VersionError as err:
            raise VersionError(f"{self.pin.file}: {err}") from err

    def read(self) -> str:
        """Return the pinned version."""
        return self._match().group(1)

    def problems(self) -> list[str]:
        """Return a mismatch between the pin and the installed package, if any."""
        package = self.pin.package
        try:
            pinned, current = self.read(), installed(package)
        except VersionError as err:
            return [str(err)]
        if pinned != current:
            return [
                f"{self.pin.file}: pins {package} {pinned}, installed {package} is {current}; "
                "run `belaypin version pin` or install the pinned version"
            ]
        return []

    def update(self) -> str:
        """Set the pin to the installed version and return it."""
        current = installed(self.pin.package)
        parse(current)
        self.path.write_text(_replace(self._match(), 1, current), "utf-8")
        return current


class Project:
    """The versioned files of one project."""

    def __init__(self, config: Config) -> None:
        """Bind the version settings of ``config``; fail when they are missing."""
        if config.version is None:
            raise VersionError("[tool.belaypin.version] is not configured")
        self.settings: VersionConfig = config.version
        self.root = config.root
        self.files = [
            _File(config.root, source, self.settings.name) for source in self.settings.sources
        ]
        self.changelog = config.root / self.settings.changelog
        self.pins = [_Pin(config.root, pin) for pin in self.settings.pins]
        self.config = config

    def read(self) -> str:
        """Return the version of the authoritative (first) source."""
        return self.files[0].read()

    def check(self) -> list[str]:
        """Return every versioning problem of the project."""
        try:
            version = self.read()
        except VersionError as err:
            return [str(err)]
        problems: list[str] = []
        try:
            parse(version)
        except VersionError as err:
            problems.append(f"{self.files[0].source.file}: {err}")
        for file in self.files[1:]:
            try:
                other = file.read()
            except VersionError as err:
                problems.append(str(err))
                continue
            if other != version:
                problems.append(f"{file.source.file}: version {other} differs from {version}")
        for file in self.files:
            problems += file.lock_problems(version)
        for pin in self.pins:
            problems += pin.problems()
        problems += vendor.check(self.config)
        if not self.changelog.is_file():
            problems.append(f"{self.settings.changelog}: missing")
        else:
            text = self.changelog.read_text("utf-8")
            problems += check_changelog(text, version, self.settings.changelog)
        return problems

    def bump(self, part: str, date: dt.date | None = None) -> str:
        """Bump the version by ``part`` and release the changelog; return the new version."""
        if part not in PARTS:
            raise VersionError(f"unknown part {part!r}")
        if problems := self.check():
            raise VersionError("fix before bumping:\n  " + "\n  ".join(problems))
        new = bumped(self.read(), part)
        today = date or dt.datetime.now().astimezone().date()
        updates = {self.changelog: release_changelog(self.changelog.read_text("utf-8"), new, today)}
        for file in self.files:
            updates.update(file.updates(new))
        for path, content in updates.items():
            path.write_text(content, "utf-8")
        return new

    def show(self) -> list[str]:
        """Return the name and version, then every pin with the installed version."""
        lines = [f"{self.settings.name} {self.read()}"]
        lines += [
            f"  requires {pin.pin.package} {pin.read()} (installed {installed(pin.pin.package)})"
            for pin in self.pins
        ]
        return lines

    def pin(self) -> list[str]:
        """Set every pin to the installed version; return one line per pin."""
        if not self.pins:
            raise VersionError("no [[tool.belaypin.version.pins]] configured")
        return [f"{pin.pin.file}: pins {pin.pin.package} {pin.update()}" for pin in self.pins]


def check_release_tag(tag: str, tags: list[str], version: str) -> list[str]:
    """Return reasons why ``tag`` is not the publishable latest release tag."""
    if tag != f"v{version}":
        return [f"tag {tag!r} does not match version v{version}"]
    if tag not in tags:
        return [f"tag {tag!r} does not exist"]
    releases: list[tuple[int, int, int]] = []
    for name in tags:
        try:
            releases.append(parse(name.removeprefix("v")))
        except VersionError:
            if name.startswith("v"):
                return [f"tag {name!r} is not vMAJOR.MINOR.PATCH"]
    latest = max(releases)
    if parse(version) != latest:
        return [f"tag {tag!r} is not the latest release tag v{'.'.join(map(str, latest))}"]
    return []
