# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Helpers for the reusable-workflow and template tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
import re
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"

# Makefile targets the reusable workflows may run (FR-WFL-001, FR-WFL-002).
CONTRACT = frozenset(
    {
        "ci-deps",
        "lint",
        "markdownlint",
        "spell",
        "typecheck",
        "reuse",
        "test",
        "build",
        "traceability-check",
        "version-check",
        "docs",
        "check",
    }
)

REMOTE = re.compile(r"^OleksiyAntonov/belaypin/\.github/workflows/([\w.-]+)@(.+)$")
LOCAL = re.compile(r"^\./\.github/workflows/([\w.-]+)$")


def load(path: Path) -> dict[str, Any]:
    """Parse a workflow; PyYAML reads the ``on`` key as ``True``."""
    data = yaml.safe_load(path.read_text("utf-8"))
    assert isinstance(data, dict), path
    if True in data:
        data["on"] = data.pop(True)
    return data


def inputs(name: str) -> dict[str, Any]:
    """Return the ``workflow_call`` inputs of a reusable workflow."""
    call = load(WORKFLOWS / name)["on"]["workflow_call"]
    result = call.get("inputs") or {}
    assert isinstance(result, dict)
    return result


def make_targets(workflow: dict[str, Any]) -> Iterator[str]:
    """Yield the make targets run by the steps of a workflow."""
    for job in workflow["jobs"].values():
        for step in job.get("steps", []):
            for line in str(step.get("run", "")).splitlines():
                match = re.match(r"\s*make\s+([\w-]+)", line)
                if match:
                    yield match.group(1)


def makefile_targets(path: Path) -> set[str]:
    """Return the targets defined by a Makefile."""
    return set(re.findall(r"^([a-z][\w-]*):", path.read_text("utf-8"), re.MULTILINE))


def check_callers(workflow: dict[str, Any], *, version: str | None) -> list[str]:
    """Check reusable-workflow calls; return the called workflow names.

    ``version`` is the required release pin for remote calls, or ``None`` when
    only local calls are allowed.
    """
    called = []
    for job in workflow["jobs"].values():
        uses = job.get("uses")
        if uses is None:
            continue
        match = (REMOTE if version else LOCAL).match(uses)
        assert match, uses
        if version:
            assert match.group(2) == f"v{version}", uses
        name = match.group(1)
        declared = inputs(name)
        given = job.get("with") or {}
        assert set(given) <= set(declared), (name, set(given) - set(declared))
        required = {key for key, spec in declared.items() if spec.get("required")}
        assert required <= set(given), (name, required - set(given))
        called.append(name)
    return called
