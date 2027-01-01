# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the Copier template (FR-TPL-001..004)."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import tomllib

from copier import run_copy
import pytest
import yaml

from belaypin import makefile
from tests.workflows import CONTRACT, ROOT, check_callers, load, makefile_targets

KINDS = ("python-library", "ha-integration", "lovelace-card")
LICENSES = ("MIT", "Apache-2.0")
RELEASE = ".github/workflows/release.yml"
VALIDATE = ".github/workflows/validate.yml"
SPDX = "SPDX-" + "License-Identifier"

COMMON = {
    ".copier-answers.yml",
    ".github/CODEOWNERS",
    ".github/copilot-instructions.md",
    ".github/dependabot.yml",
    ".github/instructions/docs.instructions.md",
    ".github/instructions/python.instructions.md",
    ".github/pull_request_template.md",
    ".github/workflows/ci.yml",
    ".github/workflows/codeql.yml",
    ".github/workflows/release.yml",
    "AGENTS.md",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md",
    "Makefile",
    "REUSE.toml",
    "SECURITY.md",
    "cspell.json",
}
EXTRA = {
    "python-library": set(),
    "ha-integration": {".github/workflows/validate.yml"},
    "lovelace-card": {
        ".github/workflows/validate.yml",
        ".github/instructions/typescript.instructions.md",
    },
}
# Files whose license does not follow the project (or that cannot hold one).
FOREIGN = {"CODE_OF_CONDUCT.md": "CC-BY-4.0", "cspell.json": None}


def version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as file:
        value = tomllib.load(file)["project"]["version"]
    assert isinstance(value, str)
    return value


@pytest.fixture(scope="module")
def source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Copy the template without git, as a local template directory."""
    path = tmp_path_factory.mktemp("source")
    shutil.copy(ROOT / "copier.yml", path)
    shutil.copytree(ROOT / "template", path / "template")
    return path


def render(source: Path, target: Path, kind: str, license_id: str = "MIT", **extra: object) -> Path:
    data = {
        "project_name": "Widget Kit",
        "repository": "ha-widget-kit",
        "description": "A demo project.",
        "kind": kind,
        "license": license_id,
        **extra,
    }
    run_copy(str(source), target, data=data, defaults=True, overwrite=True, quiet=True)
    return target


def files(root: Path) -> set[str]:
    return {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}


def test_template_pins_the_package_version() -> None:
    copier = yaml.safe_load((ROOT / "copier.yml").read_text("utf-8"))
    assert copier["belaypin_version"]["default"] == version()


@pytest.mark.parametrize("license_id", LICENSES)
@pytest.mark.parametrize("kind", KINDS)
def test_render(source: Path, tmp_path: Path, kind: str, license_id: str) -> None:
    root = render(source, tmp_path / "project", kind, license_id)
    assert files(root) == COMMON | EXTRA[kind]
    for name in files(root):
        text = (root / name).read_text("utf-8")
        assert "[[" not in text.replace("[[annotations]]", ""), name
        assert "[%" not in text, name
        expected = FOREIGN.get(name, license_id)
        if expected:
            assert f"{SPDX}: {expected}\n" in text, name
    json.loads((root / "cspell.json").read_text("utf-8"))
    tomllib.loads((root / "REUSE.toml").read_text("utf-8"))
    for name in (".copier-answers.yml", ".github/dependabot.yml"):
        assert yaml.safe_load((root / name).read_text("utf-8"))
    called = {
        name
        for path in (root / ".github" / "workflows").glob("*.yml")
        for name in check_callers(load(path), version=version())
    }
    assert "reusable-ha-validate.yml" in called or kind == "python-library"
    assert makefile_targets(root / "Makefile") >= CONTRACT
    assert makefile.check(root) == []


def test_release_per_kind(source: Path, tmp_path: Path) -> None:
    library = load(render(source, tmp_path / "lib", "python-library") / RELEASE)
    assert library["jobs"]["pypi"]["environment"]["name"] == "release"
    assert library["jobs"]["publish"]["with"] == {"approval-environment": ""}
    card = load(render(source, tmp_path / "card", "lovelace-card") / RELEASE)
    assert "pypi" not in card["jobs"]
    assert card["jobs"]["publish"]["with"] == {
        "approval-environment": "release",
        "files": "dist/widget-kit.js",
    }
    ci = load(tmp_path / "card" / ".github/workflows/ci.yml")
    assert ci["jobs"]["ci"]["with"] == {"tracked": "dist/widget-kit.js"}


def test_validate_per_kind_and_hacs(source: Path, tmp_path: Path) -> None:
    integration = load(render(source, tmp_path / "int", "ha-integration") / VALIDATE)
    assert integration["jobs"]["validate"]["with"] == {"category": "integration", "hassfest": True}
    card = load(render(source, tmp_path / "card", "lovelace-card") / VALIDATE)
    assert card["jobs"]["validate"]["with"] == {"category": "plugin"}
    root = render(source, tmp_path / "int-core", "ha-integration", hacs=False)
    assert load(root / VALIDATE)["jobs"]["validate"]["with"] == {"hacs": False, "hassfest": True}
    check_callers(load(root / VALIDATE), version=version())
    assert "for HACS releases" not in (root / "Makefile").read_text("utf-8")
    assert "hacs: false" in (root / ".copier-answers.yml").read_text("utf-8")
    root = render(source, tmp_path / "card-bundled", "lovelace-card", hacs=False)
    assert files(root) == COMMON | {".github/instructions/typescript.instructions.md"}
    assert makefile.check(root) == []


def test_validate_workflow_runs_hacs_on_request() -> None:
    workflow = load(ROOT / ".github/workflows/reusable-ha-validate.yml")
    declared = workflow["on"]["workflow_call"]["inputs"]
    assert declared["hacs"] == {
        "description": "Run the HACS validation.",
        "type": "boolean",
        "default": True,
    }
    assert "required" not in declared["category"]
    assert workflow["jobs"]["hacs"]["if"] == "inputs.hacs"
    assert workflow["jobs"]["hassfest"]["if"] == "inputs.hassfest"


def test_starter_files_are_kept(source: Path, tmp_path: Path) -> None:
    root = render(source, tmp_path / "project", "python-library")
    (root / "Makefile").write_text("# own\n", "utf-8")
    (root / "AGENTS.md").write_text("# own\n", "utf-8")
    render(source, root, "python-library")
    assert (root / "Makefile").read_text("utf-8") == "# own\n"
    assert (root / "AGENTS.md").read_text("utf-8") != "# own\n"
