# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Pin a file from a GitHub release asset into the project (FR-VND-001..003).

``pull`` asks the GitHub REST API for release ``v<version>`` of the
configured repository, downloads the configured asset, verifies it against
the SHA-256 digest GitHub publishes for it and then writes the file, its lock
file and every configured version pattern together. ``check`` verifies
offline that the file still matches its lock. Nothing is committed.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any
import urllib.request

from belaypin import __version__
from belaypin.config import Config, Vendor

_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class VendorError(Exception):
    """A release asset cannot be pinned."""


def _download(url: str, accept: str) -> bytes:
    if not url.startswith("https://"):
        raise VendorError(f"refusing non-HTTPS URL {url}")
    headers = {"Accept": accept, "User-Agent": f"belaypin/{__version__}"}
    request = urllib.request.Request(url, headers=headers)  # noqa: S310 - HTTPS checked above
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
        body: bytes = response.read()
    return body


def _find(config: Config, name: str) -> Vendor:
    for vendor in config.vendor:
        if vendor.name == name:
            return vendor
    if not config.vendor:
        raise VendorError("no [[tool.belaypin.vendor]] configured")
    raise VendorError(f"{name}: not configured; choose {', '.join(v.name for v in config.vendor)}")


def _asset(vendor: Vendor, version: str, release: Any) -> str:
    """Return the SHA-256 digest GitHub publishes for the asset of ``release``."""
    assets = release.get("assets") if isinstance(release, dict) else None
    items = [
        item for item in assets or [] if isinstance(item, dict) and item.get("name") == vendor.asset
    ]
    if len(items) != 1:
        raise VendorError(f"release v{version} of {vendor.repository} has no {vendor.asset}")
    digest, url = items[0].get("digest"), items[0].get("browser_download_url")
    prefix, _, expected = digest.partition(":") if isinstance(digest, str) else ("", "", "")
    if prefix != "sha256" or not _SHA256_RE.match(expected):
        raise VendorError(f"{vendor.asset} of release v{version} has no SHA-256 digest")
    if url != vendor.url(version):
        raise VendorError(f"{vendor.asset} of release v{version} has unexpected URL {url}")
    return expected


def _pattern(vendor: Vendor, index: int, text: str) -> re.Match[str]:
    pattern = vendor.versions[index]
    matches = list(re.finditer(pattern.pattern, text, re.MULTILINE))
    if len(matches) != 1:
        raise VendorError(f"{pattern.file}: expected exactly one match, found {len(matches)}")
    return matches[0]


def _read(root: Path, file: str) -> str:
    try:
        return (root / file).read_text("utf-8")
    except OSError as err:
        raise VendorError(f"{file}: cannot read ({err.strerror})") from err


def parse_version(value: str) -> str:
    """Return ``value`` without a ``v`` prefix; fail unless it is MAJOR.MINOR.PATCH."""
    version = value.removeprefix("v")
    if not _VERSION_RE.match(version):
        raise VendorError(f"{value!r} is not MAJOR.MINOR.PATCH")
    return version


def pull(config: Config, name: str, value: str) -> str:
    """Pin release ``value`` of vendored asset ``name``; return the line to print."""
    vendor = _find(config, name)
    version = parse_version(value)
    api = f"https://api.github.com/repos/{vendor.repository}/releases/tags/v{version}"
    try:
        release = json.loads(_download(api, "application/vnd.github+json"))
    except (OSError, ValueError) as err:
        raise VendorError(f"cannot read release v{version} of {vendor.repository}: {err}") from err
    expected = _asset(vendor, version, release)
    url = vendor.url(version)
    try:
        content = _download(url, "application/octet-stream")
    except OSError as err:
        raise VendorError(f"cannot download {url}: {err}") from err
    if (actual := hashlib.sha256(content).hexdigest()) != expected:
        raise VendorError(f"{url}: SHA-256 {actual} differs from the published {expected}")
    # Read every version file before writing anything, so a bad pattern changes nothing.
    updates: dict[str, str] = {}
    for index, pattern in enumerate(vendor.versions):
        text = updates.get(pattern.file) or _read(config.root, pattern.file)
        match = _pattern(vendor, index, text)
        updates[pattern.file] = text[: match.start(1)] + version + text[match.end(1) :]
    lock = {"version": version, "url": url, "sha256": actual}
    updates[vendor.lock] = json.dumps(lock, indent=2) + "\n"
    target = config.root / vendor.file
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    for file, text in updates.items():
        (config.root / file).write_text(text, "utf-8")
    return f"{vendor.name} {version} -> {vendor.file} (sha256 {actual})"


def _lock(root: Path, vendor: Vendor) -> dict[str, str]:
    try:
        lock = json.loads(_read(root, vendor.lock))
    except ValueError as err:
        raise VendorError(f"{vendor.lock}: not valid JSON ({err})") from err
    if not isinstance(lock, dict) or set(lock) != {"version", "url", "sha256"}:
        raise VendorError(f"{vendor.lock}: must contain exactly version, url and sha256")
    if not all(isinstance(value, str) for value in lock.values()):
        raise VendorError(f"{vendor.lock}: values must be strings")
    return lock


def _problems(root: Path, vendor: Vendor) -> list[str]:
    lock = _lock(root, vendor)
    version = lock["version"]
    problems: list[str] = []
    if not _VERSION_RE.match(version):
        problems.append(f"{vendor.lock}: version {version!r} is not MAJOR.MINOR.PATCH")
    if lock["url"] != vendor.url(version):
        problems.append(f"{vendor.lock}: url is not {vendor.url(version)}")
    try:
        actual = hashlib.sha256((root / vendor.file).read_bytes()).hexdigest()
    except OSError as err:
        problems.append(f"{vendor.file}: cannot read ({err.strerror})")
    else:
        if actual != lock["sha256"]:
            problems.append(
                f"{vendor.file}: SHA-256 {actual} differs from {vendor.lock}; "
                f"run `belaypin vendor pull {vendor.name} {version}`"
            )
    for index, pattern in enumerate(vendor.versions):
        try:
            found = _pattern(vendor, index, _read(root, pattern.file)).group(1)
        except VendorError as err:
            problems.append(str(err))
            continue
        if found != version:
            problems.append(f"{pattern.file}: records {vendor.name} {found}, locked {version}")
    return problems


def check(config: Config) -> list[str]:
    """Return every problem of the vendored files, checked offline against their locks."""
    problems: list[str] = []
    for vendor in config.vendor:
        try:
            problems += _problems(config.root, vendor)
        except VendorError as err:
            problems.append(str(err))
    return problems
