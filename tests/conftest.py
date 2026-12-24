# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Shared fixtures: a minimal project written into a temporary directory."""

from __future__ import annotations

from collections.abc import Callable
import json
from pathlib import Path
import sys
import textwrap
from typing import Any

import pytest

BASE = """\
[project]
name = "demo"
version = "1.2.3"

[tool.belaypin]
product = "`demo` tool"
author = "Jane Doe"
copyright = "2026 Jane Doe"
license = "MIT"
"""

TRACE = """
[tool.belaypin.trace]

[[tool.belaypin.trace.documents]]
file = "functional.md"
title = "Functional"
prefixes = ["FR-DEM"]

[[tool.belaypin.trace.documents]]
file = "non-functional.md"
title = "Non-functional"
prefixes = ["NFR-*"]
"""

VERSION = """
[tool.belaypin.version]

[[tool.belaypin.version.sources]]
type = "pyproject"
"""

FUNCTIONAL = """\
# Functional

| ID | Requirement | Source | Status |
| --- | --- | --- | --- |
| FR-DEM-001 | The tool shall greet. | STK-001 | Verified |
| FR-DEM-002 | The tool shall wave. | STK-001, STK-002 | Implemented |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| FR-DEM-001..002 | `greet` | `test_greet` |
"""

NON_FUNCTIONAL = """\
# Non-functional

| ID | Requirement | Status |
| --- | --- | --- |
| NFR-PERF-001 | The tool shall be fast. | Open |

| Requirement | Design element | Verification |
| --- | --- | --- |
| NFR-PERF-001 | Design | Benchmark |
"""

CHANGELOG = """\
# Changelog

## [Unreleased]

### Added

- Waving.

## [1.2.3] - 2026-01-02

- Greeting.
"""

Writer = Callable[..., Path]


@pytest.fixture
def project(tmp_path: Path) -> Writer:
    """Return a function that writes a project and returns its root."""

    def write(pyproject: str = BASE + TRACE + VERSION, files: dict[str, str] | None = None) -> Path:
        defaults = {
            "docs/requirements/functional.md": FUNCTIONAL,
            "docs/requirements/non-functional.md": NON_FUNCTIONAL,
            "CHANGELOG.md": CHANGELOG,
        }
        (tmp_path / "pyproject.toml").write_text(textwrap.dedent(pyproject), "utf-8")
        for name, content in (defaults | (files or {})).items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, "utf-8")
        return tmp_path

    return write


SYSTEM_TRACE = """
[tool.belaypin.trace]
stakeholders = "stakeholder.md"
order = ["FR-SYS", "NFR"]

[[tool.belaypin.trace.documents]]
file = "functional.md"
title = "Functional"
prefixes = ["FR-SYS"]

[[tool.belaypin.trace.documents]]
file = "non-functional.md"
title = "Non-functional"
prefixes = ["NFR-*"]

[[tool.belaypin.trace.imports]]
package = "widgetlib"
title = "Library"
prefixes = ["FR-WID", "NFR-*"]
owner = "Library"
"""

STAKEHOLDER = """\
# Stakeholder needs

| Term | Meaning |
| --- | --- |
| Greet | Say hello. |

| ID | Need | Rationale |
| --- | --- | --- |
| STK-001 | Users can greet. | Politeness. |
| STK-002 | Users can wave. | Fun. |
"""

SYSTEM_FUNCTIONAL = """\
# Functional

| ID | Requirement | Source | Status |
| --- | --- | --- | --- |
| FR-SYS-001 | The system shall greet through FR-WID-001. | STK-001 | Verified |

| Requirement | Design element | Verification |
| --- | --- | --- |
| FR-SYS-001 | `greet` | `test_greet` |
"""

SYSTEM_NON_FUNCTIONAL = """\
# Non-functional

| ID | Requirement | Status |
| --- | --- | --- |
| NFR-SEC-001 | The system shall be safe. | Verified |
| NFR-CMP-001 | The system shall be compatible. | Verified |

| Requirement | Design element | Verification |
| --- | --- | --- |
| NFR-SEC-001, NFR-CMP-001 | Design | Review |
"""

LIBRARY_MANIFEST: dict[str, Any] = {
    "schema": 1,
    "package": "widgetlib",
    "requirements": [
        {
            "id": "NFR-PERF-001",
            "document": "non-functional.md",
            "requirement": "The library shall be fast.",
            "status": "Open",
            "sources": [],
            "owner": "Library",
        },
        {
            "id": "FR-WID-001",
            "document": "functional.md",
            "requirement": "The library shall wave.",
            "status": "Verified",
            "sources": ["STK-001", "STK-002"],
            "owner": "Library",
        },
    ],
}

Installer = Callable[..., Path]


@pytest.fixture
def system(project: Writer) -> Writer:
    """Return a function that writes a system project importing ``widgetlib``."""

    def write(pyproject: str = BASE + SYSTEM_TRACE, files: dict[str, str] | None = None) -> Path:
        defaults = {
            "docs/requirements/stakeholder.md": STAKEHOLDER,
            "docs/requirements/functional.md": SYSTEM_FUNCTIONAL,
            "docs/requirements/non-functional.md": SYSTEM_NON_FUNCTIONAL,
        }
        return project(pyproject, defaults | (files or {}))

    return write


@pytest.fixture
def installed(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Installer:
    """Return a function that installs a synthetic ``widgetlib`` distribution on ``sys.path``."""

    def install(manifest: object = LIBRARY_MANIFEST, version: str = "2.0.0") -> Path:
        site = tmp_path_factory.mktemp("site")
        package = site / "widgetlib"
        package.mkdir()
        (package / "__init__.py").write_text("", "utf-8")
        text = manifest if isinstance(manifest, str) else json.dumps(manifest)
        (package / "requirements.json").write_text(text, "utf-8")
        info = site / f"widgetlib-{version}.dist-info"
        info.mkdir()
        (info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: widgetlib\nVersion: {version}\n", "utf-8"
        )
        monkeypatch.syspath_prepend(str(site))
        monkeypatch.delitem(sys.modules, "widgetlib", raising=False)
        return package

    return install
