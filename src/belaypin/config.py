# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Load and validate ``[tool.belaypin]`` of ``pyproject.toml``.

Requirements: FR-CFG-001..002, FR-AUD-001, FR-VND-001.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import tomllib
from typing import Any

from belaypin import makefile

PYPROJECT = "pyproject.toml"
VERSION_KINDS = ("pyproject", "package-json", "json", "regex")

_PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-(?:[A-Z][A-Z0-9]*|\*))*$")
_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_PACKAGE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_DISTRIBUTION_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$")
_REPOSITORY_RE = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
_LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?$")
_ENVIRONMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_TARGET_RE = re.compile(r"^[a-z][a-z0-9-]*$")
_ASSET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class ConfigError(Exception):
    """Raised when the configuration is missing or invalid."""


@dataclass(frozen=True)
class Document:
    """One requirement document in presentation order."""

    file: str
    title: str
    prefixes: tuple[str, ...]


@dataclass(frozen=True)
class Export:
    """The requirements manifest written for consuming projects."""

    file: str
    package: str
    owner: str
    needs: bool = False


@dataclass(frozen=True)
class Snapshot:
    """A committed copy of a manifest published at ``ref`` of a GitHub repository."""

    file: str
    repository: str
    ref: str
    path: str

    @property
    def url(self) -> str:
        """Download URL of the published manifest."""
        return f"https://raw.githubusercontent.com/{self.repository}/{self.ref}/{self.path}"


@dataclass(frozen=True)
class Import:
    """Requirements and needs cited from the manifest of another project.

    The manifest is read from the installed package, or from ``snapshot``.
    Without ``prefixes`` only the stakeholder needs are imported.
    """

    package: str
    title: str
    prefixes: tuple[str, ...] = ()
    owner: str | None = None
    manifest: str = "requirements.json"
    needs: bool = False
    snapshot: Snapshot | None = None


@dataclass(frozen=True)
class TraceConfig:
    """Settings of ``belaypin trace``."""

    directory: Path
    matrix: str
    related: str
    note: str | None
    stakeholder_prefix: str
    documents: tuple[Document, ...]
    stakeholders: str | None = None
    order: tuple[str, ...] = ()
    export: Export | None = None
    imports: tuple[Import, ...] = ()


@dataclass(frozen=True)
class VersionSource:
    """One file that carries the project version."""

    kind: str
    file: str
    key: str = "version"
    pattern: str = ""


@dataclass(frozen=True)
class Pin:
    """A dependency pin that must equal the installed version of ``package``."""

    package: str
    file: str
    pattern: str


@dataclass(frozen=True)
class VersionConfig:
    """Settings of ``belaypin version``."""

    name: str
    changelog: str
    sources: tuple[VersionSource, ...]
    pins: tuple[Pin, ...] = ()


@dataclass(frozen=True)
class AuditConfig:
    """Settings of ``belaypin audit``."""

    repository: str
    reviewer: str
    release_environment: str = "release"
    extra_make_targets: tuple[str, ...] = ()


@dataclass(frozen=True)
class VersionPattern:
    """A file whose single ``pattern`` match records the version of a vendored asset."""

    file: str
    pattern: str


@dataclass(frozen=True)
class Vendor:
    """A file copied from an asset of a GitHub release, pinned by a lock file."""

    name: str
    repository: str
    asset: str
    file: str
    lock: str
    versions: tuple[VersionPattern, ...] = ()

    def url(self, version: str) -> str:
        """Download URL of the asset of release ``v<version>``."""
        return f"https://github.com/{self.repository}/releases/download/v{version}/{self.asset}"


@dataclass(frozen=True)
class Config:
    """The complete project configuration."""

    root: Path
    product: str
    author: str
    copyright: str
    license: str
    trace: TraceConfig | None
    version: VersionConfig | None
    audit: AuditConfig | None = None
    vendor: tuple[Vendor, ...] = ()


class _Table:
    """Typed, strict access to one TOML table; unknown keys are errors."""

    def __init__(self, data: Any, where: str) -> None:
        if not isinstance(data, dict):
            raise ConfigError(f"{where} must be a table")
        self.data: dict[str, Any] = data
        self.where = where
        self.used: set[str] = set()

    def _get(self, key: str) -> Any:
        self.used.add(key)
        return self.data.get(key)

    def string(self, key: str, default: str | None = None) -> str:
        value = self._get(key)
        if value is None:
            if default is None:
                raise ConfigError(f"{self.where}.{key} is required")
            return default
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{self.where}.{key} must be a non-empty string")
        return value

    def optional_string(self, key: str) -> str | None:
        if self.data.get(key) is None:
            self.used.add(key)
            return None
        return self.string(key)

    def strings(self, key: str) -> tuple[str, ...]:
        value = self._get(key)
        if (
            not isinstance(value, list)
            or not value
            or not all(isinstance(item, str) and item for item in value)
        ):
            raise ConfigError(f"{self.where}.{key} must be a non-empty list of strings")
        return tuple(value)

    def boolean(self, key: str) -> bool:
        value = self._get(key)
        if value is None:
            return False
        if not isinstance(value, bool):
            raise ConfigError(f"{self.where}.{key} must be true or false")
        return value

    def table(self, key: str) -> _Table | None:
        value = self._get(key)
        return None if value is None else _Table(value, f"{self.where}.{key}")

    def tables(self, key: str, *, required: bool = True) -> list[_Table]:
        value = self._get(key)
        if value is None and not required:
            return []
        if not isinstance(value, list) or not value:
            raise ConfigError(f"{self.where}.{key} must be a non-empty array of tables")
        return [_Table(item, f"{self.where}.{key}[{index}]") for index, item in enumerate(value)]

    def done(self) -> None:
        if unknown := sorted(set(self.data) - self.used):
            raise ConfigError(f"{self.where}: unknown key(s) {', '.join(unknown)}")


def find_root(start: Path) -> Path:
    """Return the nearest directory at or above ``start`` with a belaypin ``pyproject.toml``."""
    for directory in (start.resolve(), *start.resolve().parents):
        path = directory / PYPROJECT
        if path.is_file() and "belaypin" in _read_toml(path).get("tool", {}):
            return directory
    raise ConfigError(f"no {PYPROJECT} with [tool.belaypin] at or above {start}")


def _read_toml(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text("utf-8"))
    except OSError as err:
        raise ConfigError(f"{path}: cannot read ({err.strerror})") from err
    except tomllib.TOMLDecodeError as err:
        raise ConfigError(f"{path}: {err}") from err


def _prefixes(table: _Table) -> tuple[str, ...]:
    prefixes = table.strings("prefixes")
    for prefix in prefixes:
        if not _PREFIX_RE.match(prefix):
            raise ConfigError(f"{table.where}.prefixes: invalid prefix {prefix!r}")
    return prefixes


def _document(table: _Table) -> Document:
    document = Document(table.string("file"), table.string("title"), _prefixes(table))
    table.done()
    return document


def _package(table: _Table, *, importable: bool = False) -> str:
    """Return the package: a distribution name, or a Python import name when ``importable``."""
    package = table.string("package")
    if not (_PACKAGE_RE if importable else _DISTRIBUTION_RE).match(package):
        kind = "import package" if importable else "package"
        raise ConfigError(f"{table.where}.package: invalid {kind} name {package!r}")
    return package


def _export(table: _Table) -> Export:
    export = Export(
        table.string("file"), _package(table), table.string("owner"), table.boolean("needs")
    )
    table.done()
    return export


def _relative(table: _Table, key: str) -> str:
    value = table.string(key)
    parts = value.split("/")
    if value.startswith("/") or "\\" in value or any(part in ("", ".", "..") for part in parts):
        raise ConfigError(f"{table.where}.{key} must be a relative path without . or ..")
    return value


def _snapshot(table: _Table) -> Snapshot:
    snapshot = Snapshot(
        _relative(table, "file"),
        table.string("repository"),
        table.string("ref"),
        _relative(table, "path"),
    )
    if not _REPOSITORY_RE.match(snapshot.repository):
        raise ConfigError(f"{table.where}.repository must be OWNER/NAME")
    if not _REF_RE.match(snapshot.ref) or ".." in snapshot.ref:
        raise ConfigError(f"{table.where}.ref: invalid ref {snapshot.ref!r}")
    table.done()
    return snapshot


def _import(table: _Table) -> Import:
    snapshot = table.table("snapshot")
    # The manifest of an installed package is read as a resource of its import package.
    package = _package(table, importable=snapshot is None)
    title = table.string("title")
    has_prefixes = table.data.get("prefixes") is not None
    table.used.update(("prefixes", "owner"))
    if snapshot is not None and table.data.get("manifest") is not None:
        raise ConfigError(f"{table.where}: manifest and snapshot are mutually exclusive")
    imported = Import(
        package=package,
        title=title,
        prefixes=_prefixes(table) if has_prefixes else (),
        owner=table.string("owner") if has_prefixes else None,
        manifest=table.string("manifest", "requirements.json"),
        needs=table.boolean("needs"),
        snapshot=None if snapshot is None else _snapshot(snapshot),
    )
    if not has_prefixes:
        if table.data.get("owner") is not None:
            raise ConfigError(f"{table.where}.owner requires prefixes")
        if not imported.needs:
            raise ConfigError(f"{table.where} imports nothing; set prefixes or needs = true")
    table.done()
    return imported


def _one_group(table: _Table, key: str) -> str:
    pattern = table.string(key)
    try:
        groups = re.compile(pattern).groups
    except re.error as err:
        raise ConfigError(f"{table.where}.{key}: {err}") from err
    if groups != 1:
        raise ConfigError(f"{table.where}.{key} must have exactly one group")
    return pattern


def _trace(table: _Table, root: Path) -> TraceConfig:
    documents = tuple(_document(item) for item in table.tables("documents"))
    prefixes = [prefix for document in documents for prefix in document.prefixes]
    if len(set(prefixes)) != len(prefixes):
        raise ConfigError(f"{table.where}.documents: a prefix is used twice")
    files = [document.file for document in documents]
    if len(set(files)) != len(files):
        raise ConfigError(f"{table.where}.documents: a file is listed twice")
    stakeholder = table.string("stakeholder-prefix", "STK")
    if not _PREFIX_RE.match(stakeholder) or "*" in stakeholder:
        raise ConfigError(f"{table.where}.stakeholder-prefix: invalid prefix {stakeholder!r}")
    order = table.strings("order") if table.data.get("order") is not None else ()
    table.used.add("order")
    for prefix in order:
        if not _PREFIX_RE.match(prefix) or "*" in prefix:
            raise ConfigError(f"{table.where}.order: invalid prefix {prefix!r}")
    export = table.table("export")
    config = TraceConfig(
        directory=root / table.string("dir", "docs/requirements"),
        matrix=table.string("matrix", "traceability.md"),
        related=table.string("related", "[Requirements overview](index.md)"),
        note=table.optional_string("note"),
        stakeholder_prefix=stakeholder,
        documents=documents,
        stakeholders=table.optional_string("stakeholders"),
        order=order,
        export=None if export is None else _export(export),
        imports=tuple(_import(item) for item in table.tables("imports", required=False)),
    )
    if config.matrix in files:
        raise ConfigError(f"{table.where}.matrix must not be a requirement document")
    if config.stakeholders in (*files, config.matrix):
        raise ConfigError(f"{table.where}.stakeholders must be a separate document")
    if config.export is not None and config.export.needs and config.stakeholders is None:
        raise ConfigError(f"{table.where}.export.needs requires stakeholders")
    packages = [imported.package for imported in config.imports]
    if len(set(packages)) != len(packages):
        raise ConfigError(f"{table.where}.imports: a package is imported twice")
    table.done()
    return config


def _source(table: _Table) -> VersionSource:
    kind = table.string("type")
    if kind not in VERSION_KINDS:
        raise ConfigError(f"{table.where}.type must be one of {', '.join(VERSION_KINDS)}")
    defaults = {"pyproject": PYPROJECT, "package-json": "package.json"}
    source = VersionSource(kind, table.string("file", defaults.get(kind)))
    if kind == "json":
        source = VersionSource(kind, source.file, key=table.string("key", "version"))
        if not _KEY_RE.match(source.key):
            raise ConfigError(f"{table.where}.key: invalid key {source.key!r}")
    elif kind == "regex":
        source = VersionSource(kind, source.file, pattern=_one_group(table, "pattern"))
    table.done()
    return source


def _pin(table: _Table) -> Pin:
    pin = Pin(_package(table), table.string("file"), _one_group(table, "pattern"))
    table.done()
    return pin


def _version(table: _Table, default_name: str) -> VersionConfig:
    config = VersionConfig(
        name=table.string("name", default_name),
        changelog=table.string("changelog", "CHANGELOG.md"),
        sources=tuple(_source(item) for item in table.tables("sources")),
        pins=tuple(_pin(item) for item in table.tables("pins", required=False)),
    )
    table.done()
    return config


def _audit(table: _Table) -> AuditConfig:
    config = AuditConfig(
        repository=table.string("repository"),
        reviewer=table.string("reviewer"),
        release_environment=table.string("release-environment", "release"),
        extra_make_targets=table.strings("extra-make-targets")
        if table.data.get("extra-make-targets") is not None
        else (),
    )
    if not _REPOSITORY_RE.match(config.repository):
        raise ConfigError(f"{table.where}.repository must be OWNER/NAME")
    if not _LOGIN_RE.match(config.reviewer):
        raise ConfigError(f"{table.where}.reviewer: invalid GitHub login {config.reviewer!r}")
    if not _ENVIRONMENT_RE.match(config.release_environment):
        raise ConfigError(
            f"{table.where}.release-environment: invalid name {config.release_environment!r}"
        )
    for target in config.extra_make_targets:
        if not _TARGET_RE.match(target) or target in makefile.TARGETS:
            raise ConfigError(f"{table.where}.extra-make-targets: invalid target {target!r}")
    if len(set(config.extra_make_targets)) != len(config.extra_make_targets):
        raise ConfigError(f"{table.where}.extra-make-targets has duplicates")
    table.done()
    return config


def _vendor(table: _Table) -> Vendor:
    name = table.string("name")
    if not _TARGET_RE.match(name):
        raise ConfigError(f"{table.where}.name: invalid name {name!r}")
    versions = []
    for item in table.tables("versions", required=False):
        versions.append(VersionPattern(_relative(item, "file"), _one_group(item, "pattern")))
        item.done()
    vendor = Vendor(
        name=name,
        repository=table.string("repository"),
        asset=table.string("asset"),
        file=_relative(table, "file"),
        lock=_relative(table, "lock"),
        versions=tuple(versions),
    )
    if not _REPOSITORY_RE.match(vendor.repository):
        raise ConfigError(f"{table.where}.repository must be OWNER/NAME")
    if not _ASSET_RE.match(vendor.asset):
        raise ConfigError(f"{table.where}.asset: invalid file name {vendor.asset!r}")
    if vendor.lock == vendor.file:
        raise ConfigError(f"{table.where}.lock must differ from file")
    table.done()
    return vendor


def _vendors(tool: _Table) -> tuple[Vendor, ...]:
    vendors = tuple(_vendor(item) for item in tool.tables("vendor", required=False))
    for key in ("name", "file", "lock"):
        values = [getattr(vendor, key) for vendor in vendors]
        if len(set(values)) != len(values):
            raise ConfigError(f"tool.belaypin.vendor: a {key} is used twice")
    paths = [path for vendor in vendors for path in (vendor.file, vendor.lock)]
    if len(set(paths)) != len(paths):
        raise ConfigError("tool.belaypin.vendor: a file is also used as a lock")
    return vendors


def load(root: Path) -> Config:
    """Read the configuration of the project in ``root``."""
    data = _read_toml(root / PYPROJECT)
    project_name = data.get("project", {}).get("name")
    tool = _Table(data.get("tool", {}).get("belaypin"), "tool.belaypin")
    product = tool.string("product")
    trace = tool.table("trace")
    version = tool.table("version")
    audit = tool.table("audit")
    config = Config(
        root=root,
        product=product,
        author=tool.string("author"),
        copyright=tool.string("copyright"),
        license=tool.string("license"),
        trace=None if trace is None else _trace(trace, root),
        version=None
        if version is None
        else _version(version, project_name if isinstance(project_name, str) else product),
        audit=None if audit is None else _audit(audit),
        vendor=_vendors(tool),
    )
    tool.done()
    return config
