# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Shared fixtures: a minimal project written into a temporary directory."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import textwrap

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
