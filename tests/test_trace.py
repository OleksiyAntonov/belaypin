# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the traceability matrix (FR-TRC-001..006, NFR-COMP-001)."""

from __future__ import annotations

from pathlib import Path
import shutil

import pytest

from belaypin.config import load
from belaypin.markdown import parse_tables
from belaypin.trace import Matrix, TraceabilityError, run
from tests.conftest import BASE, FUNCTIONAL, TRACE, Writer

GOLDEN = Path(__file__).parent / "fixtures" / "sample-project"


def _matrix(root: Path) -> Matrix:
    config = load(root)
    assert config.trace is not None
    return Matrix(config, config.trace)


def test_parse_tables_ignores_text_and_reads_rows() -> None:
    text = "intro | not a table\n\n| A | B |\n| :--- | ---: |\n| 1 | 2 |\n\ntext\n"
    assert parse_tables(text) == [(["A", "B"], [["1", "2"]])]


def test_golden_matrix_matches_original_generator(tmp_path: Path) -> None:
    root = tmp_path / "golden"
    shutil.copytree(GOLDEN, root)
    matrix = root / "docs" / "requirements" / "traceability.md"
    expected = matrix.read_text("utf-8")
    matrix.unlink()
    assert run(load(root), check=False, require_verified=False) == []
    assert matrix.read_text("utf-8") == expected


def test_render_summary_and_links(project: Writer) -> None:
    root = project()
    assert run(load(root), check=False, require_verified=False) == []
    text = (root / "docs/requirements/traceability.md").read_text("utf-8")
    assert "SPDX-FileCopyrightText: 2026 Jane Doe" in text
    assert "| [Functional](functional.md) | 2 | 1 | 1 | 0 | 0 |" in text
    assert "| **Total** | **3** | **1** | **1** | **1** | **0** |" in text
    assert "| STK-002 | FR-DEM-002 |" in text
    assert "| STK-001 | FR-DEM-001, FR-DEM-002 |" in text
    assert "| NFR-PERF-001 | [Non-functional](non-functional.md) | — | Open |" in text
    assert "run `belaypin trace`. Stakeholder needs (`STK`)" in text


def test_check_detects_stale_and_current(project: Writer) -> None:
    root = project()
    config = load(root)
    assert run(config, check=True, require_verified=False) == [
        f"{root / 'docs/requirements/traceability.md'} is stale; run `belaypin trace`"
    ]
    run(config, check=False, require_verified=False)
    assert run(config, check=True, require_verified=False) == []


def test_require_verified_lists_every_unverified(project: Writer) -> None:
    config = load(project())
    run(config, check=False, require_verified=False)
    assert run(config, check=False, require_verified=True) == [
        "release requires Verified: FR-DEM-002: 'Implemented'",
        "release requires Verified: NFR-PERF-001: 'Open'",
    ]


def test_require_verified_rejects_an_empty_set(project: Writer) -> None:
    empty = "| ID | Requirement | Status |\n| --- | --- | --- |\n"
    root = project(
        files={
            "docs/requirements/functional.md": empty,
            "docs/requirements/non-functional.md": empty,
        }
    )
    assert run(load(root), check=False, require_verified=True) == ["no requirements to verify"]


def test_missing_trace_configuration(project: Writer) -> None:
    assert run(load(project(BASE)), check=True, require_verified=False) == [
        "[tool.belaypin.trace] is not configured"
    ]


def test_custom_note_stakeholder_prefix_and_ordering(project: Writer) -> None:
    pyproject = BASE + TRACE.replace(
        "[tool.belaypin.trace]\n",
        '[tool.belaypin.trace]\nstakeholder-prefix = "NEED"\nnote = "Custom."\n',
    ).replace('"FR-DEM"]', '"FR-DEM", "FR-ABC"]')
    functional = (
        "| ID | Requirement | Source | Status |\n| --- | --- | --- | --- |\n"
        "| FR-DEM-001 | A. | NEED-001 | Verified |\n| FR-ABC-001 | B. | STK-001 | Verified |\n\n"
        "| Requirement | Design element | Verification |\n| --- | --- | --- |\n"
        "| FR-DEM-001, FR-ABC-001 | X | Y |\n"
    )
    root = project(pyproject, {"docs/requirements/functional.md": functional})
    run(load(root), check=False, require_verified=False)
    text = (root / "docs/requirements/traceability.md").read_text("utf-8")
    assert "```{note}\nCustom.\n```" in text
    assert "| NEED-001 | FR-DEM-001 |" in text
    assert "STK-001" not in text
    assert text.index("| FR-DEM-001 |") < text.index("| FR-ABC-001 |")


@pytest.mark.parametrize(
    ("functional", "message"),
    [
        (
            FUNCTIONAL.replace("| ID |", "| ID | Owner |").replace(
                "| --- | --- | --- | --- |", "| --- | --- | --- | --- | --- |"
            ),
            "must not have an Owner column",
        ),
        (FUNCTIONAL.replace("FR-DEM-002 |", "NFR-PERF-002 |"), "invalid ID 'NFR-PERF-002'"),
        (FUNCTIONAL.replace("FR-DEM-002 |", "FR-DEM-001 |"), "duplicate ID FR-DEM-001"),
        (FUNCTIONAL.replace("| Implemented |", "| Implemented | extra |"), "has 5 cells"),
        (FUNCTIONAL.replace("FR-DEM-001..002", "FR-DEM-001"), "FR-DEM-002 is not traced"),
        (FUNCTIONAL.replace("FR-DEM-001..002", "FR-DEM-002..001"), "invalid ID range"),
        (FUNCTIONAL.replace("FR-DEM-001..002", "FR-XYZ-001..002"), "invalid ID range"),
        (FUNCTIONAL.replace("FR-DEM-001..002", "FR-DEM-001..003"), "unknown FR-DEM-003"),
        (FUNCTIONAL.replace("FR-DEM-001..002", "bogus"), "invalid requirement reference"),
        (
            FUNCTIONAL.replace("FR-DEM-001..002", "FR-DEM-001..002, NFR-PERF-001"),
            "must be traced in",
        ),
        (FUNCTIONAL.replace("| `test_greet` |", "|"), "must have 3 cells"),
    ],
)
def test_inconsistent_data_is_rejected(project: Writer, functional: str, message: str) -> None:
    root = project(files={"docs/requirements/functional.md": functional})
    with pytest.raises(TraceabilityError, match=message):
        _matrix(root).collect()


def test_unreadable_document_is_reported(project: Writer) -> None:
    root = project()
    (root / "docs/requirements/functional.md").unlink()
    problems = run(load(root), check=False, require_verified=False)
    assert len(problems) == 1
    assert problems[0].startswith("cannot read")


def test_non_requirement_tables_are_ignored(project: Writer) -> None:
    root = project(
        files={
            "docs/requirements/functional.md": FUNCTIONAL
            + "\n| Term | Meaning |\n| --- | --- |\n| a | b |\n"
        }
    )
    assert set(_matrix(root).collect()) == {"FR-DEM-001", "FR-DEM-002", "NFR-PERF-001"}
