# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of stakeholder needs, imported and exported manifests and dependency pins.

Covers FR-TRC-007..011 and FR-VER-006 with a synthetic installed ``widgetlib``.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from belaypin.cli import main
from belaypin.config import load
from belaypin.trace import run
from belaypin.version import Project, VersionError
from tests.conftest import (
    BASE,
    LIBRARY_MANIFEST,
    STAKEHOLDER,
    SYSTEM_FUNCTIONAL,
    SYSTEM_NON_FUNCTIONAL,
    SYSTEM_TRACE,
    TRACE,
    VERSION,
    Installer,
    Writer,
)

MATRIX = "docs/requirements/traceability.md"
PINS = """
[[tool.belaypin.version.pins]]
package = "widgetlib"
file = "requirements.txt"
pattern = 'widgetlib==(\\S+)'
"""
EXPORT = """
[tool.belaypin.trace.export]
file = "src/demo/requirements.json"
package = "demo"
owner = "Library"
"""


def _manifest(**changes: Any) -> dict[str, Any]:
    manifest: dict[str, Any] = copy.deepcopy(LIBRARY_MANIFEST)
    entry = changes.pop("entry", None)
    manifest.update(changes)
    if entry is not None:
        manifest["requirements"][1].update(entry)
    return manifest


def test_system_matrix_cites_needs_and_imports(system: Writer, installed: Installer) -> None:
    installed()
    root = system()
    assert run(load(root), check=False, require_verified=False) == []
    text = (root / MATRIX).read_text("utf-8")
    assert "| Library (`widgetlib` 2.0.0) | 2 | 1 | 0 | 1 | 0 |" in text
    assert "| **Total** | **5** | **4** | **0** | **1** | **0** |" in text
    assert "| STK-001 | Users can greet. | FR-SYS-001, FR-WID-001 |" in text
    assert "## Library requirements (`widgetlib` 2.0.0)" in text
    assert "`widgetlib/requirements.json` of the installed library." in text
    rows = [
        line.split(" | ")[0]
        for line in text.splitlines()
        if " | [Non" in line or " | [Func" in line
    ]
    assert rows == ["| FR-SYS-001", "| NFR-CMP-001", "| NFR-SEC-001"]
    assert text.index("| FR-WID-001 | The library") < text.index("| NFR-PERF-001 | The library")
    assert run(load(root), check=True, require_verified=False) == []


def test_imports_without_stakeholder_document(system: Writer, installed: Installer) -> None:
    installed()
    trace = SYSTEM_TRACE.replace('stakeholders = "stakeholder.md"\n', "")
    root = system(BASE + trace)
    assert run(load(root), check=False, require_verified=False) == []
    text = (root / MATRIX).read_text("utf-8")
    assert "## Stakeholder needs cited" in text
    assert "| STK-002 | FR-WID-001 |" in text


def test_require_verified_includes_imports(system: Writer, installed: Installer) -> None:
    installed()
    root = system()
    assert run(load(root), check=False, require_verified=False) == []
    problems = run(load(root), check=False, require_verified=True)
    assert problems == ["release requires Verified: NFR-PERF-001: 'Open'"]


def test_manifest_override(system: Writer, installed: Installer, tmp_path: Path) -> None:
    installed()
    root = system()
    override = tmp_path / "override.json"
    override.write_text(json.dumps(_manifest(entry={"status": "Open"})), "utf-8")
    config = load(root)
    assert run(config, check=False, require_verified=False, manifests={"widgetlib": override}) == []
    assert "| FR-WID-001 | The library shall wave. | STK-001, STK-002 | Open |" in (
        root / MATRIX
    ).read_text("utf-8")
    assert run(config, check=False, require_verified=False, manifests={"other": override}) == [
        "--manifest: other is not an imported package"
    ]


@pytest.mark.parametrize(
    ("files", "message"),
    [
        (
            {"stakeholder.md": "| ID | Need | Owner |\n| --- | --- | --- |\n"},
            "stakeholder table must not have an Owner column",
        ),
        ({"stakeholder.md": STAKEHOLDER + "| STK-003 | x |\n"}, "'STK-003' has 2 cells"),
        ({"stakeholder.md": STAKEHOLDER + "| STK-03 | x | y |\n"}, "invalid ID 'STK-03'"),
        ({"stakeholder.md": STAKEHOLDER + "| STK-001 | x | y |\n"}, "duplicate ID STK-001"),
        ({"stakeholder.md": STAKEHOLDER + "| STK-003 | x | y |\n"}, "STK-003 is not refined"),
        (
            {"functional.md": SYSTEM_FUNCTIONAL.replace("| STK-001 |", "| STK-009 |")},
            "functional.md: FR-SYS-001 cites unknown STK-009",
        ),
        (
            {"functional.md": SYSTEM_FUNCTIONAL.replace("FR-WID-001", "FR-WID-009")},
            "functional.md: unknown requirement reference FR-WID-009",
        ),
        (
            {"stakeholder.md": STAKEHOLDER + "\nSee FR-SYS-002.\n"},
            "stakeholder.md: unknown requirement reference FR-SYS-002",
        ),
        (
            {
                "non-functional.md": SYSTEM_NON_FUNCTIONAL.replace(
                    "| NFR-CMP-001 |", "| NFR-PERF-001 |"
                ).replace("NFR-CMP-001 |", "NFR-PERF-001 |")
            },
            "NFR-PERF-001 defined locally and by widgetlib",
        ),
    ],
)
def test_inconsistent_system_is_rejected(
    system: Writer, installed: Installer, files: dict[str, str], message: str
) -> None:
    installed()
    root = system(files={f"docs/requirements/{name}": text for name, text in files.items()})
    [problem] = run(load(root), check=False, require_verified=False)
    assert message in problem


def test_requirement_outside_the_order_is_rejected(system: Writer, installed: Installer) -> None:
    installed()
    root = system(BASE + SYSTEM_TRACE.replace('["FR-SYS", "NFR"]', '["FR-SYS"]'))
    assert run(load(root), check=False, require_verified=False) == [
        "NFR-SEC-001 matches no prefix of the configured order"
    ]


@pytest.mark.parametrize(
    ("manifest", "message"),
    [
        ("{", "widgetlib manifest is not valid JSON"),
        ([], "widgetlib manifest must be a JSON object"),
        (_manifest(schema=2), "schema must be 1"),
        (_manifest(package="other"), "package must be 'widgetlib'"),
        (_manifest(requirements=[]), "has no requirements"),
        (_manifest(requirements=[1]), "requirement must be an object"),
        (_manifest(entry={"id": "XX-001"}), "invalid ID 'XX-001'"),
        (_manifest(entry={"id": "NFR-PERF-001"}), "duplicate ID NFR-PERF-001"),
        (_manifest(entry={"owner": "Other"}), "FR-WID-001 must be owned by Library"),
        (_manifest(entry={"requirement": ""}), "FR-WID-001 has no requirement text"),
        (_manifest(entry={"status": ""}), "FR-WID-001 has no status"),
        (_manifest(entry={"sources": ["bad"]}), "FR-WID-001 has invalid sources"),
        (
            _manifest(entry={"sources": ["STK-009"]}),
            "widgetlib manifest: FR-WID-001 cites unknown STK-009",
        ),
    ],
)
def test_invalid_manifest_is_rejected(
    system: Writer, installed: Installer, manifest: object, message: str
) -> None:
    installed(manifest)
    [problem] = run(load(system()), check=False, require_verified=False)
    assert message in problem


def test_missing_import_is_reported(system: Writer) -> None:
    [problem] = run(load(system()), check=False, require_verified=False)
    assert problem.startswith("cannot read the widgetlib requirements manifest")


def test_export_writes_and_checks_the_manifest(project: Writer) -> None:
    root = project(BASE + TRACE + EXPORT)
    config = load(root)
    assert run(config, check=False, require_verified=False) == []
    exported = json.loads((root / "src/demo/requirements.json").read_text("utf-8"))
    assert exported["schema"] == 1
    assert exported["package"] == "demo"
    assert [entry["id"] for entry in exported["requirements"]] == [
        "FR-DEM-001",
        "FR-DEM-002",
        "NFR-PERF-001",
    ]
    assert exported["requirements"][1] == {
        "id": "FR-DEM-002",
        "document": "functional.md",
        "requirement": "The tool shall wave.",
        "status": "Implemented",
        "sources": ["STK-001", "STK-002"],
        "owner": "Library",
    }
    assert run(config, check=True, require_verified=False) == []
    (root / "src/demo/requirements.json").write_text("{}\n", "utf-8")
    [problem] = run(config, check=True, require_verified=False)
    assert "requirements.json is stale" in problem


def test_trace_manifest_option(
    system: Writer, installed: Installer, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    installed()
    root = str(system())
    override = tmp_path / "override.json"
    override.write_text(json.dumps(LIBRARY_MANIFEST), "utf-8")
    assert main(["--root", root, "trace", "--manifest", f"widgetlib={override}"]) == 0
    assert main(["--root", root, "trace", "--manifest", "widgetlib"]) == 1
    assert "--manifest 'widgetlib' must be PACKAGE=PATH" in capsys.readouterr().err


def _pinned(project: Writer, requirement: str = "widgetlib==1.0.0\n") -> Project:
    root = project(BASE + VERSION + PINS, {"requirements.txt": requirement})
    return Project(load(root))


def test_pins_are_checked_shown_and_updated(project: Writer, installed: Installer) -> None:
    installed()
    pinned = _pinned(project)
    assert pinned.check() == [
        "requirements.txt: pins widgetlib 1.0.0, installed widgetlib is 2.0.0; "
        "run `belaypin version pin` or install the pinned version"
    ]
    assert pinned.show() == ["demo 1.2.3", "  requires widgetlib 1.0.0 (installed 2.0.0)"]
    assert pinned.pin() == ["requirements.txt: pins widgetlib 2.0.0"]
    assert (pinned.root / "requirements.txt").read_text("utf-8") == "widgetlib==2.0.0\n"
    assert pinned.check() == []


@pytest.mark.parametrize(
    ("requirement", "problem"),
    [
        (None, "requirements.txt: cannot read"),
        ("other==1.0.0\n", "requirements.txt: expected exactly one pin"),
    ],
)
def test_unreadable_pin(
    project: Writer, installed: Installer, requirement: str | None, problem: str
) -> None:
    installed()
    pinned = _pinned(project, requirement or "")
    if requirement is None:
        (pinned.root / "requirements.txt").unlink()
    [found] = pinned.check()
    assert found.startswith(problem)


def test_pin_requires_installed_package_and_pins(project: Writer) -> None:
    assert _pinned(project).check() == ["widgetlib is not installed"]
    with pytest.raises(VersionError, match=r"no \[\[tool\.belaypin\.version\.pins\]\]"):
        Project(load(project(BASE + VERSION))).pin()


def test_version_pin_command(
    project: Writer, installed: Installer, capsys: pytest.CaptureFixture[str]
) -> None:
    installed()
    root = project(BASE + VERSION + PINS, {"requirements.txt": "widgetlib==1.0.0\n"})
    assert main(["--root", str(root), "version", "pin"]) == 0
    assert capsys.readouterr().out == (
        "requirements.txt: pins widgetlib 2.0.0\nNothing committed.\n"
    )
