# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the ``[tool.belaypin]`` configuration (FR-CFG-001..003)."""

from __future__ import annotations

from pathlib import Path

import pytest

from belaypin.config import ConfigError, find_root, load
from tests.conftest import BASE, TRACE, VERSION, Writer

SNAPSHOT = """\
snapshot = { file = "needs/w.json", repository = "o/r", ref = "v1.0.0", path = "r.json" }
"""
IMPORT = """
[[tool.belaypin.trace.imports]]
package = "widgetlib"
title = "Library"
prefixes = ["FR-WID"]
owner = "Library"
"""


def test_load_defaults(project: Writer) -> None:
    config = load(project())
    assert config.product == "`demo` tool"
    assert config.trace is not None
    assert config.trace.directory == config.root / "docs/requirements"
    assert config.trace.matrix == "traceability.md"
    assert config.trace.stakeholder_prefix == "STK"
    assert config.trace.documents[1].prefixes == ("NFR-*",)
    assert config.version is not None
    assert config.version.name == "demo"
    assert config.version.sources[0].file == "pyproject.toml"


def test_sections_are_optional(project: Writer) -> None:
    config = load(project(BASE))
    assert config.trace is None
    assert config.version is None


def test_find_root_walks_up(project: Writer) -> None:
    root = project()
    nested = root / "docs" / "requirements"
    assert find_root(nested) == root.resolve()


def test_find_root_fails_without_config(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "x"\n')
    with pytest.raises(ConfigError, match=r"no pyproject.toml with \[tool.belaypin\]"):
        find_root(tmp_path)


@pytest.mark.parametrize(
    ("pyproject", "message"),
    [
        ("[project\n", "pyproject.toml"),
        ('[tool]\nbelaypin = "x"\n', "tool.belaypin must be a table"),
        (BASE.replace('author = "Jane Doe"\n', ""), r"tool.belaypin.author is required"),
        (BASE.replace('"Jane Doe"', '" "'), "must be a non-empty string"),
        (BASE + 'colour = "red"\n', r"unknown key\(s\) colour"),
        (BASE + TRACE.replace('"FR-DEM"', '"fr-dem"'), "invalid prefix 'fr-dem'"),
        (BASE + TRACE.replace('"FR-DEM"', '"NFR-*"'), "a prefix is used twice"),
        (BASE + TRACE.replace('"non-functional.md"', '"functional.md"'), "a file is listed twice"),
        (BASE + TRACE.replace('prefixes = ["FR-DEM"]', "prefixes = []"), "non-empty list"),
        (BASE + "[tool.belaypin.trace]\n", "non-empty array of tables"),
        (
            BASE
            + TRACE.replace(
                "[tool.belaypin.trace]\n", '[tool.belaypin.trace]\nmatrix = "functional.md"\n'
            ),
            "must not be a requirement document",
        ),
        (
            BASE
            + TRACE.replace(
                "[tool.belaypin.trace]\n", '[tool.belaypin.trace]\nstakeholder-prefix = "S-*"\n'
            ),
            "invalid prefix 'S-\\*'",
        ),
        (BASE + VERSION.replace('"pyproject"', '"cargo"'), "type must be one of"),
        (BASE + VERSION.replace('"pyproject"', '"regex"'), r"\.file is required"),
        (
            BASE + VERSION.replace('"pyproject"', '"regex"\nfile = "a.py"\npattern = "v"'),
            "exactly one group",
        ),
        (
            BASE + VERSION.replace('"pyproject"', '"regex"\nfile = "a.py"\npattern = "("'),
            "pattern: missing",
        ),
        (
            BASE + VERSION.replace('"pyproject"', '"json"\nfile = "m.json"\nkey = "a b"'),
            "invalid key 'a b'",
        ),
        (
            BASE
            + TRACE.replace("[tool.belaypin.trace]\n", '[tool.belaypin.trace]\norder = ["N*"]\n'),
            "order: invalid prefix 'N\\*'",
        ),
        (
            BASE
            + TRACE.replace(
                "[tool.belaypin.trace]\n", '[tool.belaypin.trace]\nstakeholders = "functional.md"\n'
            ),
            "must be a separate document",
        ),
        (BASE + TRACE + IMPORT + IMPORT, "a package is imported twice"),
        (BASE + TRACE + IMPORT + "needs = 1\n", "needs must be true or false"),
        (
            BASE + TRACE + IMPORT.replace('prefixes = ["FR-WID"]\n', ""),
            "owner requires prefixes",
        ),
        (
            BASE + TRACE + IMPORT.replace('prefixes = ["FR-WID"]\nowner = "Library"\n', ""),
            "imports nothing",
        ),
        (BASE + TRACE + IMPORT + 'manifest = "m.json"\n' + SNAPSHOT, "mutually exclusive"),
        (BASE + TRACE + IMPORT + SNAPSHOT.replace("o/r", "o r"), "must be OWNER/NAME"),
        (BASE + TRACE + IMPORT + SNAPSHOT.replace('"v1.0.0"', '"v1..0"'), "invalid ref"),
        (BASE + TRACE + IMPORT + SNAPSHOT.replace('"v1.0.0"', '"-v"'), "invalid ref"),
        (
            BASE + TRACE + IMPORT + SNAPSHOT.replace('"needs/w.json"', '"/abs.json"'),
            "relative path without",
        ),
        (
            BASE + TRACE + IMPORT + SNAPSHOT.replace('"needs/w.json"', '"a/../b.json"'),
            "relative path without",
        ),
        (
            BASE + TRACE + IMPORT + SNAPSHOT.replace('"needs/w.json"', '"a\\\\b.json"'),
            "relative path without",
        ),
        (
            BASE + TRACE + '[tool.belaypin.trace.export]\nfile = "e.json"\npackage = "demo"\n'
            'owner = "Library"\nneeds = true\n',
            "export.needs requires stakeholders",
        ),
        (
            BASE + TRACE + IMPORT.replace('"widgetlib"', '"widget-lib"'),
            "invalid import package name 'widget-lib'",
        ),
        (
            BASE + TRACE + IMPORT.replace('"widgetlib"', '"widget-"') + SNAPSHOT,
            "invalid package name 'widget-'",
        ),
        (
            BASE + TRACE + '[tool.belaypin.trace.export]\nfile = "e.json"\npackage = ".demo"\n'
            'owner = "Library"\n',
            "invalid package name '.demo'",
        ),
        (
            BASE + VERSION + '[[tool.belaypin.version.pins]]\npackage = "w"\nfile = "f"\n'
            'pattern = "w"\n',
            "pattern must have exactly one group",
        ),
    ],
)
def test_invalid_configuration(project: Writer, pyproject: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load(project(pyproject))


def test_version_name_falls_back_to_product(project: Writer) -> None:
    config = load(project(BASE.replace('name = "demo"\n', "") + VERSION))
    assert config.version is not None
    assert config.version.name == "`demo` tool"


def test_distribution_names(project: Writer) -> None:
    pyproject = (
        BASE + TRACE + '[tool.belaypin.trace.export]\nfile = "e.json"\npackage = "ha-demo.app"\n'
        'owner = "System"\n'
        + IMPORT.replace('"widgetlib"', '"widget-lib"')
        + SNAPSHOT
        + VERSION
        + '[[tool.belaypin.version.pins]]\npackage = "widget-lib"\nfile = "f"\n'
        'pattern = "widget-lib==(.*)"\n'
    )
    config = load(project(pyproject))
    assert config.trace is not None
    assert config.trace.export is not None
    assert config.trace.export.package == "ha-demo.app"
    assert config.trace.imports[0].package == "widget-lib"
    assert config.version is not None
    assert config.version.pins[0].package == "widget-lib"
