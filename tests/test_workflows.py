# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the reusable workflows (FR-WFL-001..005, NFR-SELF-001)."""

from __future__ import annotations

import pytest

from tests.workflows import (
    CONTRACT,
    ROOT,
    WORKFLOWS,
    check_callers,
    load,
    make_targets,
    makefile_targets,
)

REUSABLE = sorted(path.name for path in WORKFLOWS.glob("reusable-*.yml"))


def test_reusable_workflows_exist() -> None:
    assert REUSABLE == [
        "reusable-ci.yml",
        "reusable-codeql.yml",
        "reusable-ha-validate.yml",
        "reusable-publish.yml",
        "reusable-release-build.yml",
    ]


@pytest.mark.parametrize("name", REUSABLE)
def test_reusable_workflow_runs_only_contract_targets(name: str) -> None:
    workflow = load(WORKFLOWS / name)
    assert set(workflow["on"]) == {"workflow_call"}
    assert workflow["permissions"] == {"contents": "read"}
    assert set(make_targets(workflow)) <= CONTRACT


def test_makefile_implements_the_contract() -> None:
    assert makefile_targets(ROOT / "Makefile") >= CONTRACT


def test_belaypin_applies_its_own_workflows() -> None:
    called = {
        name
        for path in WORKFLOWS.glob("*.yml")
        if not path.name.startswith("reusable-")
        for name in check_callers(load(path), version=None)
    }
    assert called == {
        "reusable-ci.yml",
        "reusable-codeql.yml",
        "reusable-publish.yml",
        "reusable-release-build.yml",
    }


def test_publish_runs_after_approval_or_pypi() -> None:
    jobs = load(WORKFLOWS / "reusable-publish.yml")["jobs"]
    assert jobs["approve"]["if"] == "inputs.approval-environment != ''"
    for name in ("github-release", "docs"):
        assert jobs[name]["if"] == "${{ !failure() && !cancelled() }}"
