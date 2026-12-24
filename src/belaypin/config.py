# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Load and validate the ``[tool.belaypin]`` table of ``pyproject.toml`` (FR-CFG-001..002)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import tomllib
from typing import Any

PYPROJECT = "pyproject.toml"
VERSION_KINDS = ("pyproject", "package-json", "json", "regex")

_PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-(?:[A-Z][A-Z0-9]*|\*))*$")
_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class ConfigError(Exception):
    """Raised when the configuration is missing or invalid."""


@dataclass(frozen=True)
class Document:
    """One requirement document in presentation order."""

    file: str
    title: str
    prefixes: tuple[str, ...]


@dataclass(frozen=True)
class TraceConfig:
    """Settings of ``belaypin trace``."""

    directory: Path
    matrix: str
    related: str
    note: str | None
    stakeholder_prefix: str
    documents: tuple[Document, ...]


@dataclass(frozen=True)
class VersionSource:
    """One file that carries the project version."""

    kind: str
    file: str
    key: str = "version"
    pattern: str = ""


@dataclass(frozen=True)
class VersionConfig:
    """Settings of ``belaypin version``."""

    name: str
    changelog: str
    sources: tuple[VersionSource, ...]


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

    def table(self, key: str) -> _Table | None:
        value = self._get(key)
        return None if value is None else _Table(value, f"{self.where}.{key}")

    def tables(self, key: str) -> list[_Table]:
        value = self._get(key)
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


def _document(table: _Table) -> Document:
    document = Document(table.string("file"), table.string("title"), table.strings("prefixes"))
    for prefix in document.prefixes:
        if not _PREFIX_RE.match(prefix):
            raise ConfigError(f"{table.where}.prefixes: invalid prefix {prefix!r}")
    table.done()
    return document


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
    config = TraceConfig(
        directory=root / table.string("dir", "docs/requirements"),
        matrix=table.string("matrix", "traceability.md"),
        related=table.string("related", "[Requirements overview](index.md)"),
        note=table.optional_string("note"),
        stakeholder_prefix=stakeholder,
        documents=documents,
    )
    if config.matrix in files:
        raise ConfigError(f"{table.where}.matrix must not be a requirement document")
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
        source = VersionSource(kind, source.file, pattern=table.string("pattern"))
        try:
            groups = re.compile(source.pattern).groups
        except re.error as err:
            raise ConfigError(f"{table.where}.pattern: {err}") from err
        if groups != 1:
            raise ConfigError(f"{table.where}.pattern must have exactly one group")
    table.done()
    return source


def _version(table: _Table, default_name: str) -> VersionConfig:
    config = VersionConfig(
        name=table.string("name", default_name),
        changelog=table.string("changelog", "CHANGELOG.md"),
        sources=tuple(_source(item) for item in table.tables("sources")),
    )
    table.done()
    return config


def load(root: Path) -> Config:
    """Read the configuration of the project in ``root``."""
    data = _read_toml(root / PYPROJECT)
    project_name = data.get("project", {}).get("name")
    tool = _Table(data.get("tool", {}).get("belaypin"), "tool.belaypin")
    product = tool.string("product")
    trace = tool.table("trace")
    version = tool.table("version")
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
    )
    tool.done()
    return config
